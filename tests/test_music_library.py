import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

import dashboard
import music_library as m


def encode(n):
    return bytes((n >> i) & 127 for i in (21, 14, 7, 0))


def fixture(version):
    def frame(key, data):
        size = len(data)
        return key + (encode(size) if version == 4 else size.to_bytes(4, "big")) + bytes(2) + data
    frames = frame(b"TIT2", b"\x03" + "Prüfung".encode())
    frames += frame(b"TPE1", b"\1" + "Test".encode("utf-16"))
    frames += frame(b"TBPM", b"\0" + b"122")
    frames += frame(b"TKEY", b"\0" + b"02B")
    frames += frame(b"APIC", b"\0image/jpeg\0\3\0\xff\xd8\xff" + bytes(220))
    return b"ID3" + bytes([version, 0, 0]) + encode(len(frames)) + frames + b"audio"


class LibraryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cache = self.root / "index.json"
        self.folder = self.root / "album"
        self.folder.mkdir()
        self.file = self.folder / "demo.MP3"
        self.file.write_bytes(fixture(4))

    def test_id3(self):
        for version in (3, 4):
            self.file.write_bytes(fixture(version))
            row = m.read_track(self.file)
            self.assertEqual((row["title"], row["artist"], row["bpm"]), ("Prüfung", "Test", 122))
            self.assertEqual(self.file.read_bytes()[row["picture"][0]:][:3], b"\xff\xd8\xff")

    def test_keys(self):
        for src, expected in [("02B","2B"), ("Abmin","1A"), ("G#m","1A"),
                              ("Gbmaj","2B"), ("C","8B"), ("Amin","8A"), ("?","?")]:
            self.assertEqual(m.camelot(src), expected)

    def test_scan(self):
        (self.root / "bad.mp3").write_bytes(b"bad")
        data = m.scan(self.root, self.cache)
        self.assertEqual(data["skipped"], 1)
        self.assertEqual(m.scan(self.root, self.cache), data)
        self.assertEqual(self.file.read_bytes(), fixture(4))
        self.assertNotIn("path", m.public_catalog(data)["tracks"][0])
        self.file.unlink()
        with self.assertRaises(ValueError):
            m.scan(self.root, self.cache)
        self.assertEqual(m.load(self.cache), data)

    def test_range(self):
        data = m.scan(self.root, self.cache)
        uid = data["tracks"][0]["id"]
        with patch.object(m, "load", return_value=data), dashboard.ThreadingHTTPServer(
                (dashboard.HOST, 0), dashboard.Monitor) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                def request(path, headers=None):
                    conn = HTTPConnection(dashboard.HOST, server.server_port, timeout=3)
                    try:
                        conn.request("GET", "/api/" + path, headers=headers or {})
                        res = conn.getresponse()
                        return res.status, res.read()
                    finally:
                        conn.close()
                self.assertEqual(request("audio/"+uid, {"Range": "bytes=-5"}), (206, b"audio"))
                self.assertEqual(request("audio/"+uid, {"Range": "bytes=0-2"}), (206, b"ID3"))
                self.assertEqual(request("audio/"+uid, {"Range": "bytes=9999-"})[0], 416)
                self.assertEqual(request("cover/"+uid)[1][:3], b"\xff\xd8\xff")
                self.file.write_bytes(b"changed")
                self.assertEqual(request("audio/"+uid)[0], 404)
            finally:
                server.shutdown()
