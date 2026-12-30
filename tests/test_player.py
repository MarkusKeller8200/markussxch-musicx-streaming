import io
import json
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch
import player


class ClockTest(unittest.TestCase):
    def test_times(self):
        player.cache.clear()
        self.addCleanup(player.cache.clear)
        info = dict(stream_start_iso8601="source",queue=[dict(id="b")],
                    mix=dict(pair=dict(start=1.5,end=235,fade=15,next="private")))
        with patch.object(player.time,"monotonic",side_effect=[10,14,18]):
            t = player.track_times(info,dict(id="a",ms=240000))
            self.assertEqual(t,dict(length=240,end=235,fade=15,position=None))
            t = player.track_times(dict(info,mix={}),dict(id="b",ms=300000))
            self.assertEqual(t,dict(length=300,end=300,fade=4,position=3.5))
            t = player.track_times(dict(info,stream_start_iso8601="new"),dict(id="b",ms=300000))
            self.assertIsNone(t["position"])


class PlayerLayoutTest(unittest.TestCase):
    def test_times_follow_controls(self):
        html = (player.ROOT / "player.html").read_text(encoding="utf8")
        self.assertLess(html.index('class="transport"'),html.index('id="times"'))
        self.assertLess(html.index('id="level"'),html.index('id="remaining"'))
        self.assertLess(html.index('id="times"'),html.index('</main>'))


class ListenerTests(unittest.TestCase):
    def setUp(self):
        player.cache.clear()
        server=player.ThreadingHTTPServer(("127.0.0.1",0),player.Listener)
        self.url=f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.addCleanup(player.cache.clear)

    def get(self,path):
        return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.url+path,timeout=3)

    def test_frame(self):
        with self.get("/embed") as response:
            self.assertIn("frame-ancestors 'self' http: https:",response.headers["Content-Security-Policy"])
            self.assertIn(b"player.js",response.read())
        with self.get("/") as response:
            self.assertIn("frame-ancestors 'none'",response.headers["Content-Security-Policy"])
        for path in ("/api/library","/api/status","/api/profile/club","/admin","/../dashboard.py"):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.get(path)
            self.assertEqual(error.exception.code,404)

    def test_public_station_info(self):
        with patch.object(player.station_info, "settings", return_value={"name": "Radio A & B"}):
            for path in ("/", "/embed"):
                with self.get(path) as response:
                    page = response.read()
                    self.assertIn(b'Radio A &amp; B', page)
                    self.assertIn(b'href="/info"', page)
            with self.get("/info") as response:
                page = response.read().decode()
                self.assertIn("Radio A &amp; B", page)
                self.assertIn("Angabe offen", page)
                self.assertNotIn("/api/", page)
                self.assertNotIn("<script", page)

    def test_listener(self):
        data=dict(live=True,queue=[1],current=dict(title="T",artist="A",path="secret",bpm=123))
        with patch.object(player.dashboard,"live_info",return_value=data):
            with self.get("/now") as response:
                self.assertEqual(json.load(response),dict(live=True,title="T",artist="A",cover=None,bitrate=None))
            with self.assertRaises(urllib.error.HTTPError):
                self.get("/cover/"+"a"*24)
        with patch.object(player.dashboard,"upstream",return_value=io.BytesIO(b"test")):
            with self.get("/musicx.mp3") as response:
                self.assertEqual(response.read(),b"test")

    def test_reserve_and_limits(self):
        for value in ("", "2", "3", "4", "513", "12.0", " 12", "+12", "012", "1_2", "１２"):
            with self.assertRaises(ValueError):
                player.listener_slots(value)
        for limit in (5, 12, 14, 54, 104, 254, 504, 512):
            slots = player.listener_slots(str(limit))
            for _ in range(limit - 4):
                self.assertTrue(slots.acquire(False))
            self.assertFalse(slots.acquire(False))
            slots.release()
            self.assertTrue(slots.acquire(False))

    def test_slot_released_on_disconnect(self):
        from unittest.mock import Mock
        slots = player.listener_slots("5")
        client = Mock(path="/musicx.mp3", slots=slots, client_address=("127.0.0.1", 1))
        client.server.server_port = 18082
        client.headers.get_all.return_value = ["127.0.0.1:18082"]
        client.wfile.write.side_effect = BrokenPipeError()
        with patch.object(player.dashboard, "upstream", return_value=io.BytesIO(b"audio")) as upstream, \
             patch.object(player.telemetry, "peer", return_value=None), \
             patch.object(player.telemetry, "connection") as connection:
            connection.return_value.__enter__.return_value = Mock()
            player.Listener.do_GET(client)
            client.wfile.write.assert_called_once_with(b"audio")
            self.assertTrue(slots.acquire(False))
            player.Listener.do_GET(client)
            client.send_response.assert_called_once_with(503)
            self.assertEqual(upstream.call_count, 1)

    def test_full_player_rejects_before_opening_upstream(self):
        slots = player.listener_slots("5")
        with patch.object(player.Listener, "slots", slots), patch.object(player.dashboard, "upstream") as upstream:
            with slots:
                with self.assertRaises(urllib.error.HTTPError) as error:
                    self.get("/musicx.mp3")
                with error.exception as response:
                    self.assertEqual(response.code, 503)
                    self.assertEqual(response.headers["Retry-After"], "10")
                upstream.assert_not_called()
                with self.get("/embed") as response:
                    self.assertEqual(response.status, 200)
            upstream.side_effect = [OSError(), io.BytesIO(b"ok")]
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.get("/musicx.mp3")
            error.exception.close()
            with self.get("/musicx.mp3") as response:
                self.assertEqual(response.read(), b"ok")

    def test_offline(self):
        with patch.object(player.dashboard,"live_info",side_effect=OSError):
            with self.get("/now") as response:
                self.assertFalse(json.load(response)["live"])
