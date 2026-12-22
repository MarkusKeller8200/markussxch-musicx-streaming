import tempfile
import unittest
from pathlib import Path

import mp3_check


def size(n):
    return bytes((n >> shift) & 127 for shift in (21, 14, 7, 0))


def sample(version):
    frames = bytearray()
    for key, data in [(b"TPE1", b"Artist"), (b"TBPM", b"120"), (b"TKEY", b"8A"),
                      (b"TXXX", b"TAGSTUDIO_BEATGRID\0bpm=120; first=0.5; conf=0.9")]:
        n = len(data) + 1
        frames.extend(key + (size(n) if version == 4 else n.to_bytes(4, "big"))
                      + bytes(3) + data)
    return b"ID3" + bytes([version, 0, 0]) + size(len(frames)) + frames + AUDIO


AUDIO = (b"\xff\xfb\x90\x00" + bytes(413)) * 1300


class UploadTest(unittest.TestCase):
    def test_portable(self):
        for version in (3, 4):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as folder:
                a = Path(folder) / "title.mp3"
                b = Path(folder) / "alone" / "renamed.mp3"
                b.parent.mkdir()
                data = sample(version)
                a.write_bytes(data)
                b.write_bytes(data)
                result = mp3_check.check(b)
                self.assertEqual(result, mp3_check.check(a))
                self.assertEqual(result["missing_or_unreadable"], ["title", "outro"])
                self.assertEqual(result["grid_source"], "TagStudioSX")
                self.assertEqual(result["confirmed_downbeat"], "unsupported")
                self.assertEqual(b.read_bytes(), data)
                self.assertEqual(list(b.parent.iterdir()), [b])

    def test_missing_and_truncated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "untagged.mp3"
            path.write_bytes(b"ID3" + bytes([4, 0, 0]) + size(0) + AUDIO)
            self.assertEqual(mp3_check.check(path)["missing_or_unreadable"],
                             ["title", "artist", "bpm", "key", "beatgrid", "outro"])
            for data in (AUDIO, b"ID3"):
                path.write_bytes(data)
                with self.assertRaisesRegex(ValueError, "ID3 version"):
                    mp3_check.check(path)
