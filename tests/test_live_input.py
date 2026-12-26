import array
import contextlib
import getpass
import warnings
import base64
from contextlib import nullcontext
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

import live_input
import live_profiles
import station_node
from radio_files import decoder


class Studio(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.feed = live_input.Feed(self.root/"live.json")
        self.email = "studio@radio.example"
        self.secret = live_profiles.enrol(self.root,self.email,"local")
        self.keys = self.root/"sender.json"
        self.token = "Basic "+base64.b64encode(("source:"+self.secret).encode()).decode()

    def test_help(self):
        other = live_profiles.enrol(self.root,"other@radio.example","second")
        with patch.dict(os.environ,MXT_DJ_PROFILES=str(self.root/"portal/profiles.json"),
                        MXT_DJ_HOST="127.0.0.1",MXT_DJ_PORT="18091"):
            html = live_profiles.page(self.email)
            self.assertIn("127.0.0.1",html)
            self.assertIn("/local.mp3",html)
            self.assertIn('id="dj-start"',html)
            self.assertNotIn('id="dj-start"',live_profiles.page("unknown@radio.example"))
            self.assertNotIn("second",html)
            self.assertNotIn(other,html)
            self.assertNotIn(self.secret,html)
            self.assertIn("DJ-Profil",live_profiles.page("unknown@radio.example"))
            os.environ.update(MXT_DJ_HOST="studio.radio.example",MXT_DJ_PORT="30000")
            remote = live_profiles.page("other@radio.example")
            for value in ["studio.radio.example","30000","/second.mp3","VirtualDJ","Mixxx"]:
                self.assertIn(value,remote)
            self.assertNotIn("/local.mp3",remote)
            os.environ["MXT_DJ_PORT"] = ""
            self.assertIn("MXT_DJ_PORT",live_profiles.page(self.email))

    def test_private_setup(self):
        with patch.object(getpass,"getpass",return_value=self.secret) as prompt, \
                contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            live_profiles.configure(self.root,self.email,"local")
            self.assertEqual(prompt.call_count,2)
        self.assertEqual(out.getvalue()+err.getvalue(),"")
        old = self.keys.read_text()
        self.assertNotIn(self.secret,old)
        self.assertTrue(live_input.authorised("/local.mp3",self.token,self.keys))
        live_profiles.enrol(self.root,self.email,"local",self.secret)
        self.assertNotEqual(old,self.keys.read_text())
        self.assertTrue(live_input.authorised("/local.mp3",self.token,self.keys))
        self.keys.write_text(json.dumps({"/local.mp3":"0"*64}))
        self.assertFalse(live_input.authorised("/local.mp3",self.token,self.keys))

    def test_unsafe_input_cannot_overwrite_keys(self):
        old = self.keys.read_bytes()
        with patch.object(getpass,"getpass",side_effect=[self.secret,"different"]), self.assertRaises(ValueError):
            live_profiles.configure(self.root,self.email,"local")
        with patch.object(getpass,"getpass",side_effect=lambda _:warnings.warn("echo",getpass.GetPassWarning)), \
                self.assertRaises(getpass.GetPassWarning):
            live_profiles.configure(self.root,self.email,"local")
        with self.assertRaises(ValueError):
            live_profiles.enrol(self.root,self.email,"local","short")
        self.assertEqual(self.keys.read_bytes(),old)

    def test_revoke(self):
        self.assertTrue(live_input.authorised("/local.mp3",self.token,self.keys))
        self.assertFalse(live_input.authorised("/other.mp3",self.token,self.keys))
        live_profiles.enrol(self.root,self.email,"new")
        self.assertFalse(live_input.authorised("/local.mp3",self.token,self.keys))

    def test_exact_return(self):
        music = b"abcd"*9000
        output = io.BytesIO()
        quiet = bytes(live_input.BLOCK)
        live = b"\x00\x40"*8820
        self.feed.decode(io.BytesIO(quiet))
        self.assertTrue(self.feed.buffer.empty())
        self.feed.write(music[:1000],output)
        self.feed.decode(io.BytesIO(quiet+live))
        frames = self.feed.write(music[1000:],output)
        self.assertEqual(output.getvalue(),music[:1000]+live+music[1000:])
        self.assertEqual(frames,4410)
        self.assertFalse(json.loads(self.feed.status.read_bytes())["active"])
        node = station_node.Sender(self.root,"local")
        node.radio.save(active=dict(events=[dict(at=1000),dict(at=2000)]),index=1,next=2000)
        node.pause_rotation(frames)
        restored = station_node.Sender(self.root,"local").radio.state
        self.assertEqual(restored["index"],1)
        self.assertEqual(restored["next"],2100)
        self.assertEqual(restored["active"]["events"][1]["at"],2100)

    def test_live_does_not_replay_expired_spot(self):
        node = station_node.Sender(self.root,"local")
        events = [dict(at=1000,out_ms=1000,in_ms=0,gain_db=-6,entry_id="spot0"),
                  dict(at=2000,out_ms=5000,in_ms=0,entry_id="music1")]
        node.radio.save(active=dict(plan=dict(revision=7),events=events),index=0,next=1000)
        node.pause_rotation(44100*4)
        with patch.object(node.radio,"take",return_value=None), patch("sys.stderr",io.StringIO()) as err:
            node.take(5000)
            self.assertEqual(json.loads(err.getvalue())["at_ms"],1000)
        self.assertEqual(node.radio.state["index"],1)
        self.assertEqual(node.radio.state["active"]["events"][1]["at"],5000)

    def test_chunks(self):
        self.assertEqual(b"".join(live_input.packets(io.BytesIO(b"3\r\nabc\r\n0\r\n\r\n"),True)),b"abc")
        with self.assertRaises(ValueError):
            list(live_input.packets(io.BytesIO(b"5\r\nab"),True))

    @unittest.skipUnless(decoder(),"FFmpeg required")
    def test_same_mp3_output_before_during_after(self):
        # Replace only the network peer and the platform-specific file lock.
        def tone(hz, duration, fmt):
            return subprocess.check_output([decoder(),"-v","error","-f","lavfi","-i",
                f"sine=frequency={hz}:duration={duration}","-ar","44100","-ac","2","-f",fmt,"-"])
        node = station_node.Sender(self.root,"local")
        node.live = self.feed
        (self.root/"auto.mp3").write_bytes(tone(440,6,"mp3"))
        live = tone(970,1,"s16le")
        entry = dict(sha256="auto",in_ms=0,out_ms=5200,overlap_next_ms=0,next_at=5200)
        node.radio.save(next=5200)
        output = bytearray()
        headers = []
        class Listener:
            def sendall(self,data):
                if data.startswith(b"SOURCE "):
                    headers.append(data.split(b"\r\n")[0])
                else:
                    output.extend(data)

            def makefile(self,*args):
                return io.BytesIO(b"HTTP/1.0 200 OK\r\n")
        write = self.feed.write
        sent = 0
        def inject(music,encoder):
            nonlocal sent
            if sent<176400<=sent+len(music):
                self.feed.decode(io.BytesIO(live))
            sent += len(music)
            result = write(music,encoder)
            encoder.flush()
            return result
        self.feed.write = inject
        with patch.dict(os.environ,MUSICX_SOURCE="test-only"), \
             patch.object(station_node.socket,"create_connection",return_value=nullcontext(Listener())) as connect, \
             patch.object(station_node,"source_lock",return_value=nullcontext()), \
             patch.object(node,"take",side_effect=[entry,None]), \
             self.assertRaisesRegex(ValueError,"waiting for next boundary"):
            station_node.broadcast(node)
        connect.assert_called_once()
        self.assertEqual(headers,[b"SOURCE /musicx.mp3 HTTP/1.0"])
        self.assertEqual(node.radio.state["next"],6200)
        raw = subprocess.check_output([decoder(),"-v","error","-f","mp3","-i","pipe:0",
            "-ar","8000","-ac","1","-f","s16le","-"],input=bytes(output))
        samples = array.array("h",raw)
        for begin,hz in [(2400,440),(10000,970),(20000,440)]:
            segment = samples[begin:begin+3200]
            self.assertEqual(len(segment),3200)
            count = sum(a<=0<b for a,b in zip(segment,segment[1:]))
            self.assertAlmostEqual(count/.4,hz,delta=10)

    @unittest.skipUnless(decoder(),"FFmpeg required")
    def test_decoder_on_disconnect(self):
        data = subprocess.check_output([decoder(),"-v","error","-f","lavfi","-i",
            "sine=frequency=750:duration=0.7","-ar","44100","-ac","2","-b:a","192k","-f","mp3","-"])
        request = live_input.Input.__new__(live_input.Input)
        request.rfile = io.BytesIO(data)
        with socket.socket() as client:
            request.connection = client
            request.receive(self.feed,False)
        out = io.BytesIO()
        self.assertGreater(self.feed.write(b"auto",out),22050)
        self.assertTrue(out.getvalue().endswith(b"auto"))

    @unittest.skipUnless(decoder(),"FFmpeg required")
    def test_local_ingest(self):
        data = subprocess.check_output([decoder(),"-v","error","-f","lavfi","-i",
            "sine=frequency=750:duration=0.7","-ar","44100","-ac","2","-b:a","192k","-f","mp3","-"])
        with live_input.ThreadingHTTPServer(("127.0.0.1",0),live_input.Input) as server:
            server.feed = self.feed
            server.keys = self.keys
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            def connect(method, token, code):
                try:
                    sock = socket.create_connection(server.server_address,timeout=4)
                except PermissionError:
                    self.skipTest("Local socket access denied")
                self.addCleanup(sock.close)
                encoding = "Transfer-Encoding: chunked\r\n" if method=="PUT" else ""
                sock.sendall((method+" /local.mp3 HTTP/1.0\r\n"+encoding+"Authorization: "+token+
                              "\r\nContent-Type: audio/mpeg\r\n\r\n").encode())
                reply = sock.makefile("rb")
                self.assertIn(str(code).encode(),reply.readline())
                reply.close()
                return sock
            try:
                connect("SOURCE","Basic bad",401).close()
                for verb in ("SOURCE","PUT"):
                    sock = connect(verb,self.token,200)
                    connect("SOURCE",self.token,409).close()
                    if verb=="PUT":
                        sock.sendall(("%x\r\n"%len(data)).encode()+data+b"\r\n0\r\n\r\n")
                    else:
                        sock.sendall(data)
                    sock.close()
                    self.assertTrue(self.feed.owner.acquire(timeout=6))
                    self.feed.owner.release()
                    out = io.BytesIO()
                    self.assertGreater(self.feed.write(b"auto",out),22050)
                    self.assertTrue(out.getvalue().endswith(b"auto"))
            finally:
                server.shutdown()
                thread.join()
