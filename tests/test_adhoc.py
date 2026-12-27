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

    def test_duck_and_resume(self):
        import struct
        packet = adhoc_feed.Announcement
        music = struct.pack("<hh",10000,-10000)*4410
        voice = struct.pack("<hh",1000,1000)*4410
        self.feed.gap_timeout = 0
        self.feed.buffer.put(packet(voice,0,BLOCK,False,20))
        self.feed.buffer.put(self.b)
        self.feed.buffer.put(packet(voice,0,BLOCK,True,20))
        output = io.BytesIO()
        self.assertEqual(self.feed.write(music[:800],output),0)
        self.assertEqual(self.feed.write(music[800:]+music+music,output),4410)
        raw = output.getvalue()
        self.assertEqual(len(raw),4*BLOCK)
        self.assertEqual(struct.unpack_from("<hh",raw,BLOCK-4),(2000,0))
        self.assertEqual(raw[BLOCK:2*BLOCK],self.b)
        self.assertEqual(struct.unpack_from("<hh",raw,2*BLOCK),(2000,0))
        self.assertEqual(raw[3*BLOCK:],music)
        loud = struct.pack("<hh",32000,-32000)
        self.assertEqual(packet(loud,0,4,True,0).mix(loud,0),struct.pack("<hh",32767,-32768))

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
                self.assertEqual(self.feed.buffer.get(timeout=2).audio,self.a)
                self.assertEqual(self.feed.buffer.get(timeout=2),self.b)
                adhoc.command().unlink()
                self.assertEqual(self.feed.buffer.get(timeout=2).audio,self.c)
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
                self.assertEqual(self.feed.buffer.get(timeout=2).audio,self.a)
                self.assertEqual(self.feed.buffer.get(timeout=2),self.b)
                return b""
        self.feed.decode(Pipe(),pending)
        self.assertEqual(self.feed.buffer.get(timeout=2).audio,self.c)
        thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertFalse(self.feed.pending)

    def test_deadline_and_disconnect_restore_music(self):
        for mode in ("deadline","disconnect"):
            with self.subTest(mode=mode):
                feed = adhoc_feed.SessionFeed(self.root/"live.json")
                feed.gap_timeout = .5
                output = io.BytesIO()
                now = [0.]
                # Advance the session clock while the adapter waits for more PCM.
                with patch.object(adhoc_feed,"time",wraps=time) as clock:
                    clock.monotonic.side_effect = lambda:now[0]
                    worker = threading.Thread(target=feed.session,args=(self.row,),daemon=True)
                    worker.start()
                    for _ in range(100):
                        if feed.pending:
                            break
                        time.sleep(.01)
                    self.assertIsNotNone(feed.pending)
                    samples,done = feed.pending
                    samples.put(self.b)
                    samples.put(self.b)
                    for _ in range(100):
                        if feed.buffer.qsize()>=2:
                            break
                        time.sleep(.01)
                    self.assertEqual(feed.buffer.qsize(),2)
                    if mode=="deadline":
                        now[0] = 901.
                    else:
                        done.set()
                    samples.put(self.b)
                    for _ in range(200):
                        if feed.buffer.qsize()>=3:
                            break
                        time.sleep(.01)
                    self.assertEqual(feed.buffer.qsize(),3)
                    feed.gap_timeout = 0
                    self.assertEqual(feed.write(self.a*3,output),BLOCK//4)
                    worker.join(2)
                    self.assertFalse(worker.is_alive())
                raw = output.getvalue()
                self.assertEqual(len(raw),4*BLOCK)
                self.assertEqual(raw[BLOCK:2*BLOCK],self.b)
                self.assertEqual(raw[3*BLOCK:],self.a)
                for i,voice in ((0,self.a),(2,self.c)):
                    expected = adhoc_feed.Announcement(voice,0,BLOCK,i==2,12)
                    self.assertEqual(raw[i*BLOCK:(i+1)*BLOCK],expected.mix(self.a,0))

    def test_silence_then_stop_keeps_music(self):
        worker = threading.Thread(target=self.feed.session,args=(self.row,),daemon=True)
        worker.start()
        for _ in range(100):
            if self.feed.pending:
                break
            time.sleep(.01)
        self.assertIsNotNone(self.feed.pending)
        samples,done = self.feed.pending
        samples.put(bytes(BLOCK))
        for _ in range(100):
            if samples.empty():
                break
            time.sleep(.01)
        self.assertTrue(samples.empty())
        done.set()
        worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertTrue(self.feed.buffer.empty())
        output = io.BytesIO()
        self.assertEqual(self.feed.write(self.a,output),0)
        self.assertEqual(output.getvalue(),self.a)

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

    def test_https_source_policy(self):
        import ssl
        address = (2,1,6,"",("1.1.1.1",443))
        with (patch("socket.getaddrinfo",return_value=[address]),
              patch("socket.socket") as factory,
              patch.object(ssl.SSLContext,"wrap_socket",autospec=True) as wrap):
            adhoc_source.connect("dj.example")
            sock = factory.return_value.__enter__.return_value
            sock.connect.assert_called_once_with(address[-1])
            context = wrap.call_args.args[0]
            wrap.assert_called_once_with(context,sock,server_hostname="dj.example")
            self.assertGreaterEqual(context.minimum_version,ssl.TLSVersion.TLSv1_2)
            self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
            self.assertTrue(context.check_hostname)

    def test_no_private_network(self):
        for ip in ("127.0.0.1","::1","169.254.169.254","10.3.2.1","224.0.0.1"):
            with patch("socket.getaddrinfo",return_value=[(2,1,6,"",(ip,443))]):
                with self.assertRaises(ValueError):
                    adhoc_source.connect("dj.example")
