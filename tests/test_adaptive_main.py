import io
from pathlib import Path
import tempfile
import threading
import unittest
from contextlib import contextmanager, ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import adaptive_main as bridge
import dashboard
import channel_control


class Receiver(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_SOURCE(self):
        self.server.mount = self.path
        self.server.auth = self.headers.get("Authorization")
        self.send_response(200)
        self.end_headers()
        self.server.audio = self.rfile.read(24000)
        self.server.received.set()

    def do_GET(self):
        self.server.query = parse_qs(urlsplit(self.path).query)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"<iceresponse><return>1</return></iceresponse>")
        self.server.stop.set()


class BridgeTests(unittest.TestCase):
    def test_existing_main_never_recreates_containers(self):
        with tempfile.TemporaryDirectory() as root, patch.object(bridge.launcher,"HOME",Path(root)), \
                patch.object(bridge,"read_json",return_value={"adaptive":True}), patch.object(bridge,"prepare") as prepare:
            bridge.run(True)
            with bridge.launcher.lock("adaptive"):
                bridge.run(True)
            prepare.assert_not_called()

    def test_recovery_is_limited_and_respects_manual_stop(self):
        recovery = bridge.Recovery()
        with patch.object(bridge,"post") as send:
            for status in [{"status":"off"},{"status":"off","manualStop":True},
                           {"status":"stopping","manualStop":False}]:
                self.assertFalse(recovery.ready(status,0))
            self.assertTrue(recovery.ready({"status":"live"},0))
            send.assert_not_called()
            for now in [0,10,30,60,90,299]:
                recovery.ready({"status":"error","manualStop":False},now)
            self.assertEqual(send.call_count,3)
            recovery.ready({"status":"off","manualStop":False},300)
            self.assertEqual(send.call_count,4)

    def test_stop_between_check_and_recovery_wins(self):
        with tempfile.TemporaryDirectory() as root, patch.object(channel_control,"pause_marker",Path(root)/"paused"), \
                patch.object(channel_control,"worker",None), patch.object(channel_control.subprocess,"Popen") as spawn:
            channel_control.control("stop")
            self.assertTrue(channel_control.control("recover")["manualStop"])
            spawn.assert_not_called()

    def test_source_and_metadata(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Receiver) as server, ExitStack() as cleanup:
            server.stop = threading.Event()
            server.received = threading.Event()
            thread = threading.Thread(target=server.serve_forever, args=(.05,), daemon=True)
            thread.start()
            cleanup.callback(thread.join)
            cleanup.callback(server.shutdown)
            original = bridge.CLIENT.open
            payload = b"abc"*8000
            def local(url, **kwargs):
                if not isinstance(url, str):
                    return original(url, **kwargs)
                stream = io.BytesIO(payload)
                stream.headers = self
                return stream
            clock = dict(start=5, windows=[dict(zero=20, plan=dict(fade=8),
                         tracks=[dict(id="a", title="Ä & B", artist="Band")])])
            with patch.object(bridge.CLIENT, "open", local), patch.object(
                    bridge, "read_json", return_value=dict(listenerClock=clock)):
                bridge.relay(server.server_port, "test", server.stop, None)
            self.assertEqual(server.mount, "/musicx.mp3")
            self.assertEqual(server.auth, bridge.credentials("test"))
            self.assertTrue(server.received.wait(2))
            self.assertEqual(server.audio, payload)
            self.assertEqual(server.query["song"], ["Band - Ä & B"])
            self.assertEqual(server.query["mount"], [server.mount])

    def get_content_type(self):
        return "audio/mpeg"

    def test_failed_rehearsal_cannot_start_production(self):
        with tempfile.TemporaryDirectory() as root, patch.object(bridge.launcher,"HOME",Path(root)), \
                patch.object(bridge.subprocess, "run"), patch.object(bridge, "read_json", return_value={"status":"live"}), \
                patch.object(bridge, "rehearse", side_effect=RuntimeError("probe")), patch.object(bridge, "up") as up:
            with self.assertRaisesRegex(RuntimeError, "probe"):
                bridge.run(True)
            up.assert_not_called()

    def test_fallback_status_and_priority(self):
        backup = {"listenurl":"/smart.mp3", "title":"B"}
        main = {"listenurl":"/musicx.mp3", "title":"A"}
        self.assertTrue(dashboard.snapshot({"icestats":{"source":backup}})["fallback"])
        info = dashboard.snapshot({"icestats":{"source":[backup, main]}})
        self.assertEqual(info["title"], "A")
        self.assertNotIn("fallback", info)

    def test_listener_must_survive_and_receive_both_sources(self):
        primary = b"a"*144000
        backup = b"b"*144000
        @contextmanager
        def publish(*args):
            yield primary
        with patch.object(bridge, "temporary_source", publish), patch.object(
                bridge.stream_probe, "decode", return_value=[-500,500]*880+[0]*2240):
            bridge.verify_switch(io.BytesIO(primary+backup+primary), 0, "")
            for broken in (primary, primary+backup, primary+backup+backup):
                with self.assertRaises(RuntimeError):
                    bridge.verify_switch(io.BytesIO(broken), 0, "")
            with patch.object(bridge.stream_probe, "decode", return_value=[0]*4000):
                with self.assertRaisesRegex(RuntimeError, "Ersatzton"):
                    bridge.verify_switch(io.BytesIO(primary*3), 0, "")
