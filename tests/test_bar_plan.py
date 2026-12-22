import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bar_plan as bp


def analysis(bpm=120,first=.02):
    pulse = dict(phase=first%(60/bpm),quality=.8)
    return dict(bpm=bpm,seconds=180,intro=12,outro=168,tail=180,sound=0,breaks=[],
                studio=dict(first=first,bpm=bpm,conf=.95),**{"in":pulse,"out":pulse})


class BarPlanTest(unittest.TestCase):
    def setUp(self):
        self.a = dict(id="a",ms=180000,cues=[],outro_ms=162500)
        self.b = dict(self.a,id="b")
        self.old = dict(start=.02,end=179.02,fade=16,beats=32,next="/music/b.mp3")

    def test_audio_origins_without_studio(self):
        x = analysis()
        del x["studio"]
        x["downbeat"] = dict(first=.52,last=1.02,confirmed=False)
        r = bp.propose(self.a,self.b,x,x,self.old)
        self.assertEqual(r["status"],"review")
        self.assertFalse(r["downbeat_confirmed"])
        self.assertAlmostEqual(r["start_b"],.52)
        self.assertAlmostEqual(r["out_a"],161.02)

    def test_half_bar_and_outro(self):
        r = bp.propose(self.a,self.b,analysis(),analysis(),self.old)
        self.assertEqual(r["old_offset_beats"],2)
        self.assertEqual(r["status"],"review")
        self.assertFalse(r["downbeat_confirmed"])
        self.assertLessEqual(r["out_a"],162.5)
        for value in (r["out_a"],r["start_b"]):
            self.assertAlmostEqual((value-.02)/2,round((value-.02)/2))

    def test_keep_first_beat_origin_and_avoid_centre_shift(self):
        r = bp.propose(self.a,self.b,analysis(),analysis(122,1.02),self.old)
        self.assertAlmostEqual(r["start_b"],1.02)
        self.assertAlmostEqual(r["rate_b"],120/122)
        self.assertEqual(r["fade_s"],r["bars"]*2)

    def test_uncertain_grid_and_missing_analysis(self):
        x = analysis()
        x["studio"]["conf"] = .1
        self.assertEqual(bp.propose(self.a,self.b,x,analysis(),self.old)["status"],"uncertain_grid")
        self.assertEqual(bp.propose(self.a,self.b,None,analysis(),self.old)["status"],"missing_analysis")

    def test_accent_mode_rejects_ambiguous_decks_and_preserves_old_diagnostic(self):
        def propose(shifts):
            return bp.propose(self.a,self.b,analysis(),analysis(),self.old,lambda *args: shifts)
        self.assertEqual(propose([None,1])["status"],"ambiguous_downbeat")
        r = propose([2,1])
        self.assertEqual(r["old_offset_beats"],2)
        self.assertAlmostEqual(r["start_b"],.52)
        self.assertAlmostEqual(r["out_a"],161.02)
        self.assertFalse(r["downbeat_confirmed"])

    def test_separate_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root/"radio-test"
            folder.mkdir()
            live = folder/"mix.json"
            data = json.dumps({"/music/a.mp3":self.old})
            live.write_text(data)
            cache = root/"cache.json"
            cache.write_text(json.dumps({"a":analysis(),"b":analysis()}))
            state = dict(tracks=[self.a,self.b],folder=str(folder))
            with patch.object(bp.rolling,"STATE",root/"rolling.json"),patch.object(bp.smartmix,"CACHE",cache), \
                    patch.object(bp.rolling,"load",return_value=state):
                result = bp.recalculate()
            self.assertEqual(result["old_adaptive_offsets"],{"2":1})
            self.assertEqual(live.read_text(),data)
            self.assertTrue(json.loads((root/"bar-plan-preview.json").read_text())["preview_only"])
