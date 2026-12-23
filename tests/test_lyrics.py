from io import BytesIO
import unittest

import lyrics
from test_mp3_check import size


def read(*frames):
    body = b"".join(key+size(len(raw))+bytes(2)+raw for key,raw in frames)
    return lyrics.read(BytesIO(b"ID3\x04\0\0"+size(len(body))+body))


class LyricTest(unittest.TestCase):
    def test_time_codes_win_and_bad_times_fall_back(self):
        plain = (b"USLT",b"\x03deu\0"+"Zürich <b>\r\n夜".encode())
        intro = b"\x03deu\x02\x01\0"
        first = b"Start\0"+(500).to_bytes(4,"big")
        second = b" Ende\0"+(1200).to_bytes(4,"big")
        self.assertEqual(read(plain,(b"SYLT",intro+first+second)),
                         {"lines":[[500,"Start"],[1200," Ende"]]})
        for bad in (intro+second+first,intro+first[:-1],intro+b"text",b"\x03deu\x01\x01\0"+first):
            self.assertEqual(read((b"SYLT",bad),plain),{"text":"Zürich <b>\n夜"})
        self.assertEqual(read(),{})

    def test_utf16_and_missing(self):
        self.assertEqual(read((b"USLT",b"\x01eng"+"info\0Grüsse".encode("utf16"))),{"text":"Grüsse"})
        self.assertEqual(read((b"USLT",b"\x03eng\0  ")),{})
