from contextlib import closing
from datetime import date, datetime, timezone
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from zoneinfo import ZoneInfo

from relay_plan import planned, window
from relay_sequence import BLOCK


class Plan(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name)/"events.sqlite"
        self.day = date(2027,1,4)
        self.now = datetime(2027,1,4,11,tzinfo=timezone.utc).timestamp()-.1
        self.url = "https://news.radio.example/live"
        self.allowed = [dict(name="Studio",url=self.url,until="2027-01-04")]
        self.event = dict(id="A",date="",mode="relay",start=720,end=721,days=[0],
                          source="Studio",url=self.url,until="2027-01-04",
                          intro=dict(id="a"*24,ms=100),outro=dict(id="b"*24,ms=100))
        self.rules = [self.event]
        self.intro,self.news,self.outro = [c*(BLOCK//2) for c in
                                          (b"\x00\x11",b"\x00\x22",b"\x00\x33")]
        self.clips = {"a"*24:self.intro,"b"*24:self.outro}
        self.contacts = []
        self.stop = False

    def feed(self, url):
        self.contacts.append(url)
        yield self.news
        yield self.news
        yield self.news
        raise TimeoutError()

    def play(self, **kw):
        workspace = {"values":{"musicx.week.v1":json.dumps(self.rules)}}
        return planned(workspace,"A",self.day,ledger=self.db,clips=self.clips,
                       source=self.feed,catalog=lambda:self.allowed,busy=lambda:False,
                       wall=lambda:self.now,clock=lambda:0,cancelled=lambda:self.stop,**kw)

    def result(self):
        with closing(sqlite3.connect(self.db)) as db:
            rows = db.execute("SELECT * FROM relay_log").fetchall()
        self.assertEqual(len(rows),1)
        self.assertNotIn(self.url,str(rows))
        return rows[0][2]

    def test_drop_and_replay(self):
        self.assertEqual(list(self.play()),[self.intro,self.news,self.news,self.outro])
        self.assertEqual(self.result(),"interrupted")
        self.assertEqual(list(self.play()),[])
        self.assertEqual(self.contacts,[self.url])

    def test_cancel_after_first_live_sample(self):
        player = self.play()
        self.assertEqual(next(player),self.intro)
        self.assertEqual(next(player),self.news)
        self.stop = True
        self.assertEqual(list(player),[self.outro])
        self.assertEqual(self.result(),"cancelled")

    def test_midnight_revocation(self):
        self.event.update(start=1439,end=0)
        self.now += 719*60
        self.assertEqual(list(self.play()),[])
        self.assertEqual(self.result(),"not_approved")
        self.assertFalse(self.contacts)

    def test_revoked_while_playing(self):
        player = self.play()
        self.assertEqual(next(player),self.intro)
        self.allowed.clear()
        self.assertEqual(list(player),[self.outro])
        self.assertEqual(self.result(),"revoked")

    def test_adjacent_program_overlaps_intro(self):
        self.rules.append(dict(id="B",mode="set",start=680,end=720,days=[0]))
        self.assertEqual(list(self.play()),[])
        self.assertEqual(self.result(),"conflict")
        self.assertFalse(self.contacts)

    def test_bad_audio(self):
        self.clips["b"*24] = bytes(BLOCK)
        self.assertFalse(list(self.play()))
        self.assertEqual(self.result(),"invalid_input")
        self.assertFalse(self.contacts)

    def test_wrong_duration(self):
        self.event["outro"]["ms"] = 99
        self.assertFalse(list(self.play()))
        self.assertEqual(self.result(),"invalid_input")

    def test_late(self):
        self.now += 10
        self.assertFalse(list(self.play()))
        self.assertEqual(self.result(),"missed")
        self.assertFalse(self.contacts)

    def test_zurich(self):
        zone = ZoneInfo("Europe/Zurich")
        self.event.update(days=[6],start=150,end=210)
        with self.assertRaises(ValueError):
            window(self.event,date(2027,3,28),zone)
        _,start,end,_ = window(self.event,date(2027,10,31),zone)
        self.assertEqual(end-start,7200)

    def test_missing_approval(self):
        self.allowed = []
        self.assertEqual(list(self.play()),[])
        self.assertEqual(self.result(),"not_approved")
        self.assertFalse(self.contacts)

    def test_unavailable_before_intro(self):
        self.feed = lambda url: iter(())
        self.assertEqual(list(self.play()),[])
        self.assertEqual(self.result(),"unavailable")

    def test_missing_clip(self):
        del self.clips["b"*24]
        self.assertFalse(list(self.play()))
        self.assertEqual(self.result(),"invalid_input")
        self.assertFalse(self.contacts)

    def test_cancel_does_not_read_another_block(self):
        def once(url):
            yield self.news
            self.fail("read beyond cancelled intro")
        self.feed = once
        player = self.play()
        self.assertEqual(next(player),self.intro)
        self.stop = True
        self.assertEqual(list(player),[self.outro])
        self.assertEqual(self.result(),"cancelled")
