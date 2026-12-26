import array
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import inserts
import pilot_fixture
import publish_plan
import station_node
from local_playout import timeline, utc_ms
from station_api import Core


START = "2035-01-01T00:00:00Z"


def item(name, length=30000):
    return dict(track_id=name,sha256=name,in_ms=0,out_ms=length,overlap_next_ms=3000)


class Inserts(unittest.TestCase):
    def test_fixed_time_preempts_periodic_and_returns_to_music(self):
        tracks = [item("a"),item("b")]
        media = {"id.mp3":item("id",5000),"news.mp3":item("news",8000)}
        config = dict(jingle=dict(file="id.mp3",every=1),
                      spots=[dict(at="2035-01-01T00:00:32Z",file="news.mp3",priority=90),
                             dict(at="2035-01-01T00:00:30Z",file="id.mp3"),
                             dict(at="2034-12-31T23:59:59Z",file="id.mp3")])
        skipped = []
        entries,length = inserts.compile_plan(tracks,media,config,START,
                            lambda i,r:skipped.append((i,r)),90000)
        events = timeline(dict(station_id="radio",schema_version="0.1",revision=1,
                          starts_at=START,entries=entries),"radio",lambda _:30000)
        self.assertCountEqual(skipped,[(2,"conflict"),(3,"outside")])
        self.assertEqual([e["track_id"] for e in entries[:6]],["a","b","news","b","id","a"])
        self.assertEqual(events[2]["at"],utc_ms(START)+32000)
        self.assertEqual(entries[1]["out_ms"],entries[3]["in_ms"])
        self.assertGreaterEqual(length,90000)
        self.assertEqual(tracks[0]["overlap_next_ms"],3000)

    def test_ties_and_adjacent_spots(self):
        media = {"a":item("a",5000),"b":item("b",5000)}
        config = dict(spots=[dict(at=START,file="b"),dict(at=START,file="a"),
                             dict(at="2035-01-01T00:00:05Z",file="a")])
        skipped = []
        entries,_ = inserts.compile_plan([item("song")],media,config,START,
                        lambda i,r:skipped.append((i,r)),10000)
        self.assertEqual([e["track_id"] for e in entries],["b","a","song"])
        self.assertEqual(skipped,[(2,"conflict")])

    def test_bad_settings(self):
        for extra in ({"every":True},{"every":0},{"gain_db":1},{"gain_db":-25},
                      {"file":"../a.mp3"},{"file":"absent.mp3"}):
            rule = dict(file="a.mp3",every=2)
            rule.update(extra)
            with self.assertRaises(ValueError):
                inserts.sources({"jingle":rule},Path("music"),[Path("music/a.mp3")])

    @unittest.skipUnless(pilot_fixture.decoder(),"FFmpeg required")
    def test_import_sync_level_and_return(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            pilot_fixture.generate(root/"tones")
            (root/"core").mkdir()
            (root/"sender").mkdir()
            core = Core(root/"core","local",{k:str(i)*48 for i,k in enumerate(("admin","sender","worker"))})
            def fetch(method,path,body=None,role="sender"):
                key = str(("admin","sender","worker").index(role))*48
                code,data = core.dispatch(method,path,"Bearer "+key,body or b"")
                self.assertEqual(code,200)
                return data
            config = {"jingle":{"file":"c.mp3","every":2,"gain_db":-6},
                      "starts_at":START,"spots":[{"file":"c.mp3","at":"2035-01-01T00:10:00Z"}]}
            with patch.dict(os.environ,MXT_STATION="local",MXT_JOBS=str(root/"jobs"),MXT_KIB_S="0"):
                plan = publish_plan.publish(root/"tones"/"music",fetch,inserts=config)
            sender = station_node.Sender(root/"sender","local",fetch)
            self.assertTrue(sender.sync())
            now = utc_ms(plan["starts_at"])
            played = []
            for _ in range(7):
                e = sender.take(now)
                played.append(e)
                now = e["next_at"]
            self.assertEqual([i for i,e in enumerate(played) if "gain_db" in e],[2,5])
            self.assertNotEqual(played[2]["sha256"],played[3]["sha256"])
            self.assertEqual(played[1]["overlap_next_ms"],0)
            clip = dict(played[2],out_ms=2000)
            def peak(gain):
                raw = b"".join(station_node.pcm(sender.root,dict(clip,gain_db=gain)))
                self.assertEqual(len(raw),44100*2*4)
                return max(map(abs,array.array("h",raw)))
            self.assertAlmostEqual(peak(-6)/peak(0),.501,delta=.01)

            with contextlib.redirect_stderr(io.StringIO()) as log:
                resumed = sender.take(utc_ms(START)+700000)
                sender.take(resumed["next_at"])
            missed = json.loads(log.getvalue())
            self.assertEqual(missed["event"],"spot_missed")
            self.assertEqual(missed["at_ms"],utc_ms(START)+600000)
            self.assertEqual(missed["revision"],plan["revision"])

            (root/"late").mkdir()
            late = station_node.Sender(root/"late","local",fetch)
            self.assertTrue(late.sync())
            with contextlib.redirect_stderr(io.StringIO()) as log:
                late.take(utc_ms(START)+700000)
            self.assertEqual(json.loads(log.getvalue()),missed)
