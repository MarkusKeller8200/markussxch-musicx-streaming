import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dj_tags
import smartmix as mix


class OutroTest(unittest.TestCase):
    def setUp(self):
        self.a = dict(id="a",ms=354429,cues=[262579])
        self.b = dict(id="b",ms=302106,cues=[])
        self.x = dict(seconds=354.4,outro=332,tail=349,bpm=128,
                      breaks=[],out=dict(quality=.8,phase=.12))
        self.y = dict(seconds=302,intro=0,sound=0,bpm=124,
                      breaks=[],**{"in":dict(quality=.8,phase=.01)})

    def test_faded_outro(self):
        p = mix.planned(self.a,self.b,self.x,self.y)
        self.assertEqual((p["beats"],p["end"]-p["fade"],p["end"]),(0,332,336))
        self.assertIsNone(mix.planned(self.a,self.b,dict(self.x,seconds=300),self.y))
        self.assertIsNone(mix.planned(self.a,self.b,dict(self.x,outro=354),self.y))

    def test_named_cue(self):
        track = dict(self.a,outro_ms=310123)
        p = mix.planned(track,self.b,None,None)
        self.assertAlmostEqual(p["end"]-p["fade"],310.123)
        p = mix.planned(track,self.b,self.x,dict(self.y,bpm=128))
        self.assertGreater(p["beats"],0)
        self.assertLessEqual(p["end"]-p["fade"],310.123)
        self.assertAlmostEqual((p["end"]-.12)*128/60,round((p["end"]-.12)*128/60),places=4)

    def test_labels(self):
        raw = b"\x01\x01"
        for ms,label in [(121000,b"Energy 7"),(150000,b"Outro"),(162000,b"Mix Out")]:
            body = bytes(2)+ms.to_bytes(4,"big")+bytes(6)+label+b"\0"
            raw += b"CUE\0"+len(body).to_bytes(4,"big")+body
        named = []
        points = dj_tags.cues(b"\x01\x01"+base64.b64encode(raw),named)
        self.assertEqual(named,[150000,162000])
        self.assertEqual(points,[121000,150000,162000])

    def test_metrics(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(mix,"CACHE",Path(tmp)/"cache"):
            plan = dict(folder=tmp,tracks=[self.a,self.b])
            mix.update(plan,dict(a=self.x,b=self.y))
            info, _ = mix.metrics(plan,0)
            self.assertEqual(info["adaptive"],0)
            self.assertIn("Outro",info["reason"])
            self.assertEqual(info["pair"]["next"],"/music/b.mp3")
