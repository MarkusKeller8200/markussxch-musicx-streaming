import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bar_plan
import build_info
import pilot_report
import live_check


class ReleaseStudio(unittest.TestCase):
    def test_navigation_and_history(self):
        with patch.object(build_info,"metadata",return_value=dict(version="0.3.0",tag="",commit="",dirty=False,label="Test")), \
             patch.object(build_info,"notes",return_value=[("0.4.0","2026-12-25","FUTURE_RELEASE_SENTINEL"),("0.3.0","2026-12-23","<script>"),("0.2.0","2026-12-22","OLDER_RELEASE_SENTINEL")]):
            html = build_info.render(build_info.read("dashboard/index.html"))
            self.assertIn('href="#releases"',html)
            self.assertIn('Version 0.3.0</a>',html)
            self.assertIn('data-pages="releases"',html)
            self.assertIn("23.12.2026",html)
            self.assertIn("&lt;script&gt;",html)
            self.assertIn("OLDER_RELEASE_SENTINEL",html)
            self.assertNotIn("FUTURE_RELEASE_SENTINEL",html)
            self.assertNotIn("<!-- release-notes -->",html)
            self.assertNotIn("OLDER_RELEASE_SENTINEL",build_info.release_notes("missing"))

    def test_confirmation_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            key="a"*24
            name=root/(key+".mp3")
            name.write_bytes(b"fixture")
            entry=dict(sha=hashlib.sha256(name.read_bytes()).hexdigest(),shift=0,bpm=120,
                       origin=.5,profile=[120,0,.8,0,.8,120,0,.9,None,None])
            export=root/"local.json"
            export.write_text(json.dumps(dict(version=1,records=[entry])))
            resolve=bar_plan.confirmations(export,root)
            x=dict(bpm=120,seconds=180,intro=12,outro=168,tail=180,sound=0,breaks=[],
                   studio=dict(first=0,bpm=120,conf=.9),**{k:dict(phase=0,quality=.8) for k in ("in","out")})
            track=dict(id=key,ms=180000,cues=[],outro_ms=162500)
            self.assertEqual(resolve(track,x,(0,.5)),1)
            self.assertEqual(resolve(track,x,(.5,.5)),0)
            self.assertIsNone(resolve(track,x,(.2,.5)))
            self.assertIsNone(resolve(track,dict(x,bpm=121),(0,.5)))
            with patch.object(bar_plan.smartmix,"decision",return_value=(dict(beats=16,end=170,start=0),"")):
                result=bar_plan.propose(track,dict(track,id="b"*24),x,x,None,confirmed=resolve)
                self.assertEqual(result["confirmed_offsets"],[1,None])
                self.assertFalse(result["downbeat_confirmed"])
                self.assertAlmostEqual(result["out_a"]%2,.5)
            name.write_bytes(b"other")
            self.assertIsNone(bar_plan.confirmations(export,root)(track,x,(0,.5)))
            export.write_text(json.dumps(dict(version=1,records=[entry,entry])))
            with self.assertRaises(ValueError):
                bar_plan.confirmations(export,root)

    def test_source_change_is_not_a_successful_run(self):
        rows=[dict(time=i*60,source="A",ms=live_check.TARGET+i*1500)
              for i in range(live_check.DURATION//60+1)]
        self.assertTrue(live_check.summary(rows)["passed"])
        for row in rows[-3:]:
            row["source"]="B"
        report=live_check.summary(rows)
        self.assertEqual(report["unmet"],["source"])
        self.assertEqual(report["current_ok_seconds"],120)
        self.assertEqual(report["remaining_ok_seconds"],live_check.DURATION-120)
        self.assertFalse(report["passed"])

    def test_short_runs_are_not_endurance_evidence(self):
        rows=[dict(time=0,start=True,clients=1,seconds=10,standalone=True),
              dict(reserve_ms=49*3600000,sender_free=50),
              dict(reserve_ms=48*3600000,sender_free=50),
              dict(time=10,free_percent=50,cpu=dict(cpu=20,cpu0=30),available_kib=4096,
                   io=dict(read_kib=1,write_kib=2,rx_bytes=1,tx_bytes=2)),
              dict(time=10,completed=True,clients=1,seconds=10,slowest_kbit_s=192,
                   gaps=0,audio_ok=True,projected_tb_30_days=.062)]
        def check(profile):
            return pilot_report.evaluate(map(json.dumps,rows),profile)["warnings"]
        self.assertEqual(check(None),[])
        self.assertIn("Lauf kürzer als 72 h",check("nas72"))
        self.assertIn("Weniger als 10 Hörer",check("nas72"))
        self.assertIn("Lauf kürzer als 48 h",check("vps48"))
        self.assertIn("Keine Renderzeiten",check("vps48"))
