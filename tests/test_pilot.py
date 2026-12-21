import array
import math
import runpy
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = runpy.run_path(str(ROOT / "pilot/start.py"))
detect = runpy.run_path(str(ROOT / "pilot.py"))["frequencies"]


class PilotTest(unittest.TestCase):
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
