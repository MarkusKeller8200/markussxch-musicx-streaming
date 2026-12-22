import array
import math
import runpy
import tempfile
import unittest
import wave
import dj_check
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = runpy.run_path(str(ROOT / "pilot/start.py"))
detect = runpy.run_path(str(ROOT / "pilot.py"))["frequencies"]


class PilotTest(unittest.TestCase):
    def test_deck_offset(self):
        for delay in (-80, 0, 115):
            pcm = [0]*48000
            for hz, offset in [(1600, 0), (2400, delay*8)]:
                for t in (1.25, 2.5, 4.5):
                    for i in range(960):
                        pcm[int(t*8000)-480+offset+i] += int(1600*math.sin(math.pi*i/960)**2 *
                                                               math.sin(math.tau*hz*i/8000))
            self.assertEqual(dj_check.timing(pcm,6),[delay]*3)
            with self.assertRaises(RuntimeError):
                dj_check.timing(pcm[:28000],6)

    def test_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.wav"
            source["write_audio"](path)
            with wave.open(str(path)) as audio:
                self.assertEqual(audio.getnchannels(), 2)
                self.assertEqual(audio.getframerate(), 44100)
                self.assertEqual(audio.getnframes(), 4 * 44100)
                pcm = array.array("h", audio.readframes(4 * 44100))
                self.assertEqual(pcm[::2], pcm[1::2])
                self.assertEqual(max(pcm), 2100)

    def test_detector(self):
        self.assertEqual(detect([0] * 16000), set())
        tone = [int(2000 * math.sin(math.tau * 440 * n / 8000)) for n in range(8000)]
        self.assertEqual(detect(tone), {440})

    def test_config(self):
        make = source["icecast_config"]
        with self.assertRaises(ValueError):
            make("<bad>")
        root = ET.fromstring(make("a" * 48))
        self.assertEqual(root.findtext("listen-socket/port"), "8000")
        self.assertEqual(root.findtext("authentication/source-password"), "a" * 48)
        self.assertNotEqual(root.findtext("authentication/admin-password"), "a" * 48)
