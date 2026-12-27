from contextlib import closing
from datetime import datetime
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from adhoc_feed import SessionFeed, Announcement, pump
from ci_relay import write_clip
from relay_sequence import BLOCK
import scheduled


class Schedule(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = self.root/"schedule.json"
        self.catalog = self.root/"approved.json"
        env = patch.dict(os.environ,MXT_RELAY_OUT=str(self.root),MXT_RELAY_FILE=str(self.catalog))
        env.start()
        self.addCleanup(env.stop)
        source = dict(name="Radio",url="https://radio.example/test",until="2099-12-31")
        self.catalog.write_text(json.dumps([source]))
        self.day = datetime.now(ZoneInfo("Europe/Zurich")).date()
        row = dict(id="event",mode="relay",date=str(self.day),days=[self.day.weekday()],
                   source=source["name"],url=source["url"],until=source["until"],start=60,end=61)
        (self.root/"clips").mkdir()
        for n,key in enumerate(("intro","outro"),1):
            ident = str(n)*24
            write_clip(self.root/"clips"/(ident+".wav"),bytes([0,n])*(BLOCK//2))
            row[key] = dict(id=ident,ms=100)
        self.plan.write_text(json.dumps([row]))
        self.feed = SessionFeed(self.root/"live.json")
        self.pcm = bytes([0,3])*(BLOCK//2)
        self.cue = time.time()+.4
        for module in ("scheduled","relay_plan","relay_dispatch"):
            mock = patch(module+".window",side_effect=lambda r,d,z: (
                (self.cue,self.cue+.1,self.cue+60,self.cue+60.1) if d==self.day else None))
            mock.start()
            self.addCleanup(mock.stop)

    def result(self):
        with closing(sqlite3.connect(self.root/"relay.sqlite3")) as db:
            return db.execute("SELECT result FROM relay_log").fetchall()

    def test_ticket(self):
        ticket = scheduled.ticket(self.plan.read_bytes(),"event",self.day)
        source,_,allowed = scheduled.permission(ticket)
        self.assertEqual(source["name"],"Radio")
        self.assertTrue(allowed())
        with self.assertRaises(ValueError):
            scheduled.permission(ticket+"a")
        self.catalog.write_text("[]")
        self.assertFalse(allowed())
        with self.assertRaises(ValueError):
            scheduled.permission(ticket)

    def test_no_signal(self):
        scheduled.poll(self.feed,lambda *args:None,Announcement)
        self.assertTrue(self.feed.buffer.empty())
        self.assertEqual(self.result(),[("unavailable",)])

    def test_revoked_before_cue(self):
        def remote(key,samples,done):
            self.plan.write_text("[]")
        scheduled.poll(self.feed,remote,Announcement)
        self.assertTrue(self.feed.buffer.empty())
        self.assertEqual(self.result(),[("cancelled_before_start",)])

    def test_busy(self):
        called = threading.Event()
        with self.feed.owner:
            scheduled.poll(self.feed,lambda *args:called.set(),Announcement)
        self.assertFalse(called.is_set())
        self.assertTrue(self.feed.buffer.empty())
        self.assertEqual(self.result(),[("studio_busy",)])

    def test_stale_audio(self):
        self.cue = time.time()+.8
        def remote(key,samples,done):
            samples.put_nowait(self.pcm)
        scheduled.poll(self.feed,remote,Announcement)
        self.assertTrue(self.feed.buffer.empty())
        self.assertEqual(self.result(),[("unavailable",)])

    def test_return_once(self):
        (self.root/"jingle-defaults.json").write_text('{"bank":"default","duck":18}')
        def remote(key,samples,done):
            scheduled.permission(key[5:])
            class Stream:
                def read(inner,size):
                    return b"" if done.wait(.04) else self.pcm
            pump(Stream(),samples,done)
        worker = threading.Thread(target=scheduled.poll,args=(self.feed,remote,Announcement))
        worker.start()
        intro = self.feed.buffer.get(timeout=3)
        self.assertEqual((intro.returning,intro.duck),(False,18))
        self.assertEqual(self.feed.buffer.get(timeout=2),self.pcm)
        self.catalog.write_text("[]")
        block = self.feed.buffer.get(timeout=2)
        while isinstance(block,bytes):
            block = self.feed.buffer.get(timeout=2)
        self.assertTrue(block.returning)
        worker.join(3)
        self.assertFalse(worker.is_alive())
        scheduled.poll(self.feed,remote,Announcement)
        self.assertTrue(self.feed.buffer.empty())
        self.assertEqual(self.result(),[("revoked",)])
