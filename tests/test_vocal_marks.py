from pathlib import Path
import tempfile
import unittest

from test_mp3_check import size
import vocal_marks


class VocalTest(unittest.TestCase):
    def read(self, *frames):
        data = b"".join(key+size(len(raw))+bytes(2)+raw for key,raw in frames)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"song.mp3"
            path.write_bytes(b"ID3\x04\0\0"+size(len(data))+data)
            return vocal_marks.read(path,10000)

    def test_confirmed_ranges(self):
        def tag(v):
            return b"TXXX", b"\x03MUSICX_VOCALS_MS\0"+v
        self.assertEqual(self.read(tag(b"[]")),{"ranges":[]})
        self.assertEqual(self.read(tag(b"[[100,400]]")),{"ranges":[[100,400]]})
        for v in (b"[[2,8],[4,5]]",b"[[false,30]]",b"[[0,10001]]",b"broken"):
            self.assertIsNone(self.read(tag(v)))
        self.assertIsNone(self.read(tag(b"[]"),tag(b"[]")))

    def test_lyrics_only_keep_timestamps(self):
        for encoding,codec in [(1,"utf16"),(3,"utf8")]:
            data = bytes([encoding])+b"eng\x02\x01"+("\0Test\0").encode(codec)+(300).to_bytes(4,"big")
            self.assertEqual(self.read((b"SYLT",data)),{"onsets":[300]})
            self.assertIsNone(self.read((b"SYLT",data[:-1])))
