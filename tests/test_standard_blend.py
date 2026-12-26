import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import channel_report
import smartmix
import test_channel


class StandardBlend(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cache = self.root/"analysis.json"
        self.cache.write_text(json.dumps({"a":{"seconds":60, "outro":59, "out":{"quality":.1}},
                                          "b":{"in":{"quality":.8}}}))
        (self.root/"mix.json").write_text("{}")
        self.enterContext(patch.object(smartmix,"CACHE",self.cache))
        self.enterContext(patch("dashboard.mix_policy",return_value={"mode":"prefer"}))
        self.render = self.enterContext(patch("shadow_mix.render",return_value=({"mode":"none"},bytes(16))))

    def prepare(self):
        a,b = (dict(id=k,title=k,ms=60000) for k in ("a","b"))
        return test_channel.prepare(a,b,self.root,lambda:(0,0))[0]

    def test_planned_standard_is_fallback_but_not_failure(self):
        detail = self.prepare()
        self.render.assert_called_once()
        self.assertEqual(self.render.call_args.args[1],"classic")
        self.assertEqual(detail["reason"],"Beat am Mixpunkt unsicher")
        log = self.root/"report.jsonl"
        rows = [dict(detail,event="plan",time=1),dict(event="played",stamp=detail["stamp"],time=2)]
        log.write_text("".join(json.dumps(row)+"\n" for row in rows))
        result = channel_report.report(log,now=3)
        self.assertEqual((result["completed"],result["fallback"],result["failures"]),(1,1,0))

    def test_missing_analysis_is_not_planned(self):
        self.cache.write_text("{}")
        self.prepare()
        self.assertEqual(self.render.call_args.args[1],"prefer")

    def test_stale_successor_is_not_planned(self):
        (self.root/"mix.json").write_text(json.dumps({"/music/a.mp3":{"next":"/music/c.mp3"}}))
        self.prepare()
        self.assertEqual(self.render.call_args.args[1],"prefer")

    def test_missing_expected_pair_is_not_planned(self):
        with patch.object(smartmix,"planned",return_value={"fade":4}):
            self.prepare()
        self.assertEqual(self.render.call_args.args[1],"prefer")
