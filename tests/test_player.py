import io
import json
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch
import player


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

    def test_offline(self):
        with patch.object(player.dashboard,"live_info",side_effect=OSError):
            with self.get("/now") as response:
                self.assertFalse(json.load(response)["live"])
