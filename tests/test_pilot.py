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
        for delay in (-80, 0, 40, 45, 115):
            pcm = [0]*48000
            for hz, offset in [(1600, 0), (2400, delay*8)]:
                for t in (1.25, 2.5, 4.5):
                    for i in range(960):
                        pcm[int(t*8000)-480+offset+i] += int(1600*math.sin(math.pi*i/960)**2 *
                                                               math.sin(math.tau*hz*i/8000))
            self.assertEqual(dj_check.timing(pcm,6,step_ms=1),[delay]*3)
            self.assertEqual(dj_check.timing(pcm,6),[delay]*3)
            self.assertEqual(dj_check.timing(pcm*4,6,4),[delay]*12)
            with self.assertRaises(RuntimeError):
                dj_check.timing(pcm[:28000],6)

    def test_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for tone in (440,660):
                (folder/f"{tone}.mp3").write_bytes(str(tone).encode())
            pairs = dj_check.trial_pairs(folder,.5,24,15)
            self.assertEqual(len(pairs),8)
            self.assertEqual([v["start"] for v in pairs.values() if v["fade"] == 15],
                             [.5,.52,.5,.52])
            self.assertEqual([v["next"] for v in pairs.values()],list(pairs)[1:]+list(pairs)[:1])
        self.assertTrue(dj_check.trial_summary(([20]*3+[0]*3)*2)["improved"])
        self.assertFalse(dj_check.trial_summary([20]*12)["improved"])
        with self.assertRaises(ValueError):
            dj_check.trial_summary([20]*9)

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

    def test_standalone_limits(self):
        from unittest.mock import patch
        import os
        make = source["icecast_config"]
        with patch.dict(os.environ, {"MXT_RESERVE":"4"}, clear=True):
            self.assertEqual(ET.fromstring(make("a"*48)).findtext("limits/clients"), "12")
            for raw in ("", "2", "3", "4", "513", " 3", "012", "+12", "1_2", "１２"):
                os.environ["MXT_CLIENTS"] = raw
                with self.assertRaises(ValueError):
                    make("a"*48)
            for raw in ("5", "12", "512"):
                os.environ["MXT_CLIENTS"] = raw
                self.assertEqual(ET.fromstring(make("a"*48)).findtext("limits/clients"), raw)

    def test_config(self):
        make = source["icecast_config"]
        with self.assertRaises(ValueError):
            make("<bad>")
        root = ET.fromstring(make("a" * 48))
        self.assertEqual(root.findtext("listen-socket/port"), "8000")
        self.assertEqual(root.findtext("authentication/source-password"), "a" * 48)
        self.assertNotEqual(root.findtext("authentication/admin-password"), "a" * 48)
        self.assertIsNone(root.find("mount"))
        adaptive = ET.fromstring(make("b" * 48, adaptive=True))
        self.assertEqual(adaptive.findtext("limits/sources"), "2")
        self.assertEqual(adaptive.findtext("mount/mount-name"), "/musicx.mp3")
        self.assertEqual(adaptive.findtext("mount/fallback-mount"), "/smart.mp3")
        self.assertEqual(adaptive.findtext("mount/fallback-override"), "1")
