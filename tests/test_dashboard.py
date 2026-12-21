import io
import json
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch

import dashboard as d


class DashboardTest(unittest.TestCase):
    def test_only_expected_mount(self):
        mount = {"listenurl": "http://localhost:8000/musicx.mp3", "listeners": 0}
        other = dict(mount, listenurl="http://localhost:8000/wrong.mp3", listeners=59)
        for source in (mount, [other, mount]):
            status = d.snapshot({"icestats": {"source": source}})
            self.assertTrue(status["live"])
            self.assertEqual(status["listeners"], 0)
            self.assertNotIn("listenurl", status)
        for source in (None, [], other):
            status = d.snapshot({"icestats": {"source": source}})
            self.assertFalse(status["live"])
            self.assertTrue(status["online"])

    def setUp(self):
        self.server = d.ThreadingHTTPServer((d.HOST, 0), d.Monitor)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, path, headers=None):
        conn = HTTPConnection(d.HOST, self.server.server_port, timeout=5)
        try:
            conn.request("GET", path, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_scope(self):
        for path in d.FILES:
            self.assertEqual(self.get(path)[0], 200)
        for path in ("/admin/stats.xsl", "/../pilot.py", "/compose.yaml"):
            self.assertEqual(self.get(path)[0], 404)
        self.assertEqual(self.get("/", {"Host": "example.invalid"})[0], 403)
        self.assertEqual(self.get("/api/status", {"Sec-Fetch-Site": "cross-site"})[0], 403)

    @patch("dashboard.upstream")
    def test_proxy(self, upstream):
        upstream.return_value = io.BytesIO(b"audio" * 1200)
        self.assertEqual(self.get(d.MOUNT), (200, b"audio" * 1200))
        upstream.assert_called_once_with(d.MOUNT)
        upstream.side_effect = TimeoutError()
        self.assertEqual(self.get(d.MOUNT)[0], 503)
        self.assertFalse(json.loads(self.get("/api/status")[1])["online"])
