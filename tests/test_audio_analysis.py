import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import audio_analysis as audio


class AnalysisTest(unittest.TestCase):
    level = [0]*500+[400]*5000+[0]*500

    def clicks(self, shift=0):
        bass = [0]*6000
        for i in range(510,5500,50):
            bass[i+(shift if i>=3000 else 0)] = 100
        return bass

    def test_missing_tempo(self):
        a = audio.analyse_signal(self.clicks(),self.level,None)
        self.assertEqual(a["tempoSource"],"audio")
        self.assertAlmostEqual(a["bpm"],120)
        self.assertTrue(a["grid"]["stable"])
        self.assertIsNone(a["downbeat"])
        self.assertTrue(4.5 <= a["intro"] <= 5)
        self.assertTrue(54.5 <= a["outro"] <= 55)

    def test_phase_shift(self):
        a = audio.analyse_signal(self.clicks(10),self.level,120)
        self.assertEqual(a["tempoSource"],"id3")
        self.assertFalse(a["grid"]["stable"])
        self.assertAlmostEqual(a["grid"]["driftMs"],100,delta=10)

    def test_weak_or_silent(self):
        with self.assertRaises(ValueError):
            audio.analyse_signal([0]*6000,[0]*6000,120)
        for bpm in (None,120):
            a = audio.analyse_signal([0]*6000,self.level,bpm)
            self.assertIsNone(a["grid"])
            self.assertEqual(a["bpm"],bpm)

    def test_file_change(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(audio,"analyse",return_value={"intro":5}) as run:
            path = Path(tmp)/"a.mp3"
            cache = Path(tmp)/"cache.db"
            path.write_bytes(b"test")
            t = dict(size=4,stamp=path.stat().st_mtime_ns,id="a",ms=60000,bpm=120)
            for _ in range(2):
                self.assertEqual(audio.cached(cache,t,path),{"intro":5})
            self.assertEqual(run.call_count,1)
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                audio.cached(cache,t,path)
            t.update(size=7,stamp=path.stat().st_mtime_ns)
            audio.cached(cache,t,path)
            self.assertEqual(run.call_count,2)
