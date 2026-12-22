import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import live_check
import mix_audit
import smartmix


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.a = dict(id="a", ms=180000, cues=[])
        self.b = dict(id="b", ms=180000, cues=[])
        self.x = dict(seconds=180, intro=10, outro=170, sound=0, tail=180,
                      bpm=120, breaks=[], **{k:dict(phase=0,quality=.9) for k in ("in","out")})

    def test_reason(self):
        for y, expected in [(None,"fehlt"),(dict(self.x,bpm=136),"Tempo"),
                            (dict(self.x,breaks=[[2,4]]),"Folgetitel"),
                            (dict(self.x,sound=13),"Zeitfenster"),
                            (dict(self.x,**{"in":{"quality":.1}}),"unsicher")]:
            pair, reason = smartmix.decision(self.a,self.b,self.x,y)
            self.assertIsNone(pair)
            self.assertIn(expected,reason)

    def test_stale_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = root/"cache.json"
            cache.write_text(json.dumps(dict(a=self.x,b=self.x)))
            (root/"mix.json").write_text(json.dumps({"/music/a.mp3":{"next":"/music/c.mp3"}}))
            with patch.object(smartmix,"CACHE",cache):
                info, _ = smartmix.metrics(dict(folder=tmp, tracks=[self.a,self.b]),0)
            self.assertFalse(info["pair"])
            self.assertIn("bestätigter",info["reason"])

    def test_waveforms(self):
        def signal(offset, level):
            return ([100 if (i-offset)%50 < 5 else 1 for i in range(18000)], [level]*18000)
        pair = smartmix.transition(self.a,self.b,self.x,self.x)
        def measure(right):
            return mix_audit.compare(pair,self.x,self.x,signal(0,100),right)
        self.assertEqual(measure(signal(0,100))["review"],[])
        data = measure(signal(10,50))
        self.assertEqual(data["phase_ms"],[100]*3)
        self.assertAlmostEqual(data["level_delta_db"],-6,places=1)
        self.assertEqual(measure(([0]*18000,[0]*18000))["phase_ms"],[None]*3)

    def test_trial_keeps_plan_and_cues(self):
        def signal(offset):
            return ([100 if (i-offset)%50 < 5 else 1 for i in range(18000)], [1]*18000)
        pair = smartmix.transition(self.a,self.b,self.x,self.x)
        def check(offset):
            args = pair,self.x,self.x,signal(0),signal(offset)
            return mix_audit.trial(*args,mix_audit.compare(*args))
        self.assertIsNone(check(0))
        self.assertIsNone(check(20))
        self.assertEqual(check(-7)["skip_beats"],4)
        result = check(7)
        self.assertEqual(result["shift_ms"],70)
        self.assertEqual(result["phase_ms"],[0,0,0])
        self.assertEqual(pair["start"],0)
        pair["cue"] = True
        self.assertIsNone(check(7))

    def test_monitor(self):
        target = live_check.TARGET
        rows = [dict(source="one",ms=target+(i%2)*2000,time=i*60) for i in range(2881)]
        self.assertTrue(live_check.summary(rows)["passed"])
        self.assertFalse(live_check.summary(rows[:-1])["passed"])
        for update in [dict(source="two"),dict(ms=target-1),dict(source=None),dict(time=180)]:
            changed = [rows[0],dict(rows[1],**update),*rows[2:]]
            self.assertFalse(live_check.summary(changed)["passed"])
