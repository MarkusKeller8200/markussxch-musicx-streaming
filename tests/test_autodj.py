import math
import tempfile
import unittest
from pathlib import Path

import autodj as dj
from dj_check import overlap
from mp3_duration import length_ms


class RotationTests(unittest.TestCase):
    def test_harmonic(self):
        for key in ("1A", "12A", "2A", "1B"):
            self.assertTrue(dj.harmonic("1A", key))
        self.assertFalse(dj.harmonic("1A", "2B"))
        self.assertFalse(dj.harmonic("1A", "11A"))

    def test_cycle(self):
        songs = [dict(id=i, title=f"Titel {i}", artist=f"Act {i%15}",
                      genre="Demo", key="8A", bpm=120+i%5, ms=240000)
                 for i in range(90)]
        plan = dj.rotate(songs, seed=17)
        self.assertGreaterEqual(sum(t["ms"]-dj.FADE for t in plan), 14400000)
        self.assertEqual(len({dj.identity(t) for t in plan}), len(plan))
        for i, t in enumerate(plan):
            self.assertTrue(dj.compatible(plan[i-1], t))
            for j in range(1, dj.GAP+1):
                self.assertFalse(dj.artists(t) & dj.artists(plan[i-j]))
        with self.assertRaises(ValueError):
            dj.rotate([dict(t, artist="Solo") for t in songs])

    def test_featuring(self):
        self.assertEqual(dj.artists({"artist":"A feat. B & C"}), {"a","b","c"})
        self.assertFalse(dj.compatible({"key":"1A","bpm":120}, {"key":"1A","bpm":125}))

    def test_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"demo.mp3"
            header = bytes.fromhex("ff fb 90 00")
            frame = header + bytes(413)
            xing = header + bytes(32) + b"Xing" + (1).to_bytes(4,"big") + (100).to_bytes(4,"big")
            path.write_bytes(xing.ljust(417, b"\0") + frame*99)
            self.assertEqual(length_ms(path), (2612, "Xing"))
            path.write_bytes(frame*10)
            self.assertEqual(length_ms(path), (261, "CBR estimate"))
            path.write_bytes(b"broken")
            with self.assertRaises(ValueError):
                length_ms(path)

    def test_overlap_requires_both(self):
        waves = [[2000*math.sin(math.tau*f*n/8000) for n in range(8000)]
                 for f in (440,660)]
        self.assertEqual(overlap(waves[0]+waves[1]), 0)
        self.assertEqual(overlap([x+y for x,y in zip(*waves)]), 1)
