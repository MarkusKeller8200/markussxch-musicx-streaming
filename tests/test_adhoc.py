import io
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import adhoc
import adhoc_feed
import adhoc_source
from ci_relay import write_clip
from relay_sequence import BLOCK


class Session(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.catalog = self.root/"approved.json"
        self.catalog.write_text(json.dumps([dict(name="Test",url="https://dj.example/test",until="2099-12-31")]))
        env = patch.dict(os.environ,MXT_ADHOC=str(self.root),MXT_RELAY_OUT=str(self.root),
                         MXT_RELAY_FILE=str(self.catalog))
        env.start()
        self.addCleanup(env.stop)
        self.feed = adhoc_feed.SessionFeed(self.root/"live.json")
        self.a,self.b,self.c = [bytes([0,v])*(BLOCK//2) for v in (1,2,3)]
        for key,pcm in (("a",self.a),("b",self.c)):
            write_clip(self.root/("intro.wav" if key=="a" else "outro.wav"),pcm)
        self.row = dict(id="session",source="dj",minutes=15,at=time.time())
        adhoc.command().write_text(json.dumps(self.row))

    def test_inputs_and_return(self):
        for direct in (True,False):
            self.row["source"] = "dj" if direct else next(iter(adhoc.choices()))
            adhoc.command().write_text(json.dumps(self.row))
            sent = threading.Event()
            def provider(ident,samples,done):
                samples.put(self.b)
                samples.put(self.b)
                sent.set()
            with patch.object(adhoc_feed,"remote",provider):
                thread = threading.Thread(target=self.feed.session,args=(self.row,),daemon=True)
                thread.start()
                if direct:
                    for _ in range(100):
                        if self.feed.pending:
                            break
                        time.sleep(.01)
                    self.assertIsNotNone(self.feed.pending)
                    provider("session",*self.feed.pending)
                self.assertTrue(sent.wait(2))
                self.assertEqual(self.feed.buffer.get(timeout=2),self.a)
                self.assertEqual(self.feed.buffer.get(timeout=2),self.b)
                adhoc.command().unlink()
                self.assertEqual(self.feed.buffer.get(timeout=2),self.c)
                thread.join(2)
                self.assertFalse(thread.is_alive())
                self.assertIsNone(self.feed.pending)
                self.assertTrue(self.feed.buffer.empty())

    def test_direct_gate_and_disconnect(self):
        thread = threading.Thread(target=self.feed.session,args=(self.row,),daemon=True)
        thread.start()
        for _ in range(100):
            if self.feed.pending:
                break
            time.sleep(.01)
        pending = self.feed.pending
        self.assertIsNotNone(pending)
        class Pipe:
            count = 0
            def read(inner,n):
                inner.count += 1
                if inner.count<=2:
                    return self.b
                self.assertEqual(self.feed.buffer.get(timeout=2),self.a)
                self.assertEqual(self.feed.buffer.get(timeout=2),self.b)
                return b""
        self.feed.decode(Pipe(),pending)
        self.assertEqual(self.feed.buffer.get(timeout=2),self.c)
        thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertFalse(self.feed.pending)

    def test_no_signal_or_unarmed(self):
        self.feed.decode(io.BytesIO(self.b))
        self.assertTrue(self.feed.buffer.empty())
        adhoc.command().unlink()
        self.feed.session(self.row)
        self.assertTrue(self.feed.buffer.empty())

    def test_approval_and_clips(self):
        self.row["source"] = next(iter(adhoc.choices()))
        adhoc.validate(self.row)
        self.catalog.write_text("[]")
        with self.assertRaises(KeyError):
            adhoc.validate(self.row)
        self.row["source"] = "dj"
        write_clip(self.root/"outro.wav",self.a)
        with self.assertRaises(ValueError):
            adhoc.validate(self.row)

    def test_jingle_banks(self):
        folder = self.root/"Club"
        folder.mkdir()
        write_clip(folder/"intro.wav",self.b)
        self.assertEqual(list(adhoc.banks()),["default"])
        write_clip(folder/"outro.wav",self.c)
        key = next(k for k,v in adhoc.banks().items() if v==folder.resolve())
        self.assertEqual(adhoc.validate(dict(self.row,bank=key)),(self.b,self.c))
        with self.assertRaises(KeyError):
            adhoc.jingles("../Club")
        write_clip(folder/"outro.wav",bytes(BLOCK))
        with self.assertRaises(ValueError):
            adhoc.jingles(key)

    def test_conflict(self):
        (self.root/"schedule.json").write_text(json.dumps([
            dict(id="set",mode="set",days=list(range(7)),start=0,end=1439)]))
        with self.assertRaisesRegex(ValueError,"reserved"):
            adhoc.validate(self.row)

    def test_no_private_network(self):
        for ip in ("127.0.0.1","::1","169.254.169.254","10.3.2.1","224.0.0.1"):
            with patch("socket.getaddrinfo",return_value=[(2,1,6,"",(ip,443))]):
                with self.assertRaises(ValueError):
                    adhoc_source.connect("dj.example")
