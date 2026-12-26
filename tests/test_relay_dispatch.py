from datetime import date, datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest
import wave

from ci_relay import write_clip
from relay_dispatch import WavClips, upcoming, release, wait_for_plan, dispatch
from relay_sequence import BLOCK


class Dispatch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root/"plan.json"
        self.ledger = self.root/"ledger.db"
        self.row = dict(id="news",mode="relay",date="",days=[0],start=0,end=5,
                        source="Studio",url="https://news.radio.example/live",until="2040-12-31",
                        intro=dict(id="a"*24,ms=100,title="unused"),
                        outro=dict(id="b"*24,ms=100))
        self.now = datetime(2027,1,3,22,59,59,tzinfo=timezone.utc).timestamp()
        self.snapshot = {"values":{"musicx.week.v1":json.dumps([self.row]),"extra":"private"}}

    def test_weekly_intro_before_midnight(self):
        release(self.snapshot,self.path)
        self.assertNotIn("private",self.path.read_text())
        self.assertNotIn("unused",self.path.read_text())
        self.assertEqual(upcoming(self.snapshot,self.now,self.ledger),
                         (self.now+.9,"news",date(2027,1,4)))

    def test_no_automatic_publication(self):
        self.assertIsNone(wait_for_plan(self.path,self.ledger,timeout=.01))
        self.assertFalse(self.ledger.exists())
        release(self.snapshot,self.path)
        self.assertIsNone(wait_for_plan(self.path,self.ledger,stopped=lambda:True))

    def test_ambiguous_ids(self):
        self.snapshot["values"]["musicx.week.v1"] = json.dumps([self.row,self.row])
        with self.assertRaises(ValueError):
            release(self.snapshot,self.path)
        self.assertFalse(self.path.exists())

    def test_skip_spring_gap(self):
        self.row.update(start=150,end=185,days=[6])
        self.snapshot["values"]["musicx.week.v1"] = json.dumps([self.row])
        now = datetime(2027,3,28,tzinfo=timezone.utc).timestamp()
        self.assertEqual(upcoming(self.snapshot,now,self.ledger)[2],date(2027,4,4))

    def test_files(self):
        key = "a"*24
        path = self.root/(key+".wav")
        pcm = b"\x00\x20"*(BLOCK//2)
        write_clip(path,pcm)
        clips = WavClips(self.root)
        self.assertEqual(clips[key],pcm)
        with self.assertRaises(ValueError):
            clips["../"+key]
        write_clip(path,bytes(BLOCK))
        with self.assertRaises(ValueError):
            clips[key]
        with wave.open(str(path),"wb") as f:
            f.setparams((1,2,44100,0,"NONE",""))
            f.writeframes(pcm)
        with self.assertRaises(ValueError):
            clips[key]
        path.write_bytes(b"incomplete")
        with self.assertRaises(ValueError):
            clips[key]

    def test_replaced_plan_does_not_contact_source(self):
        from unittest.mock import patch
        release(self.snapshot,self.path)
        with patch("relay_dispatch.time.time",return_value=self.now):
            selected = wait_for_plan(self.path,self.ledger,timeout=1)
        self.assertIsNotNone(selected)
        self.path.write_text("[]")
        with patch("relay_dispatch.planned") as run:
            list(dispatch(selected,self.path,self.ledger,self.root,catalog=list,source=None,busy=None))
            self.assertTrue(run.call_args.kwargs["cancelled"]())

    def test_sender_resumes_at_exact_pcm_frame(self):
        from io import BytesIO
        from live_input import Feed
        from relay_sequence import transition
        clips = WavClips(self.root)
        intro,news,outro = (value*(BLOCK//2) for value in
                            (b"\x00\x11",b"\x00\x22",b"\x00\x33"))
        for key,pcm in (("a",intro),("b",outro)):
            write_clip(self.root/(key*24+".wav"),pcm)
        def station():
            yield intro  # stale preflight sample
            yield news
            raise TimeoutError
        events = []
        sequence = transition(clips["a"*24],station(),clips["b"*24],44100,
                              live=True,report=events.append)
        feed = Feed(self.root/"status.json")
        music = bytes(range(256))*100
        out = BytesIO()
        feed.write(music[:4096],out)
        feed.decode(BytesIO(b"".join(sequence)))
        frames = feed.write(music[4096:],out)
        self.assertEqual(events,["interrupted"])
        self.assertEqual(frames,3*BLOCK//4)
        self.assertEqual(out.getvalue(),music[:4096]+intro+news+outro+music[4096:])
