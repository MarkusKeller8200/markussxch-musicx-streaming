import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

from local_playout import LocalPlayout, timeline, utc_ms
from stream_probe import decoder


START = "2026-12-22T12:00:00Z"
ZERO = utc_ms(START)


def schedule(hashes, revision=1):
    return dict(schema_version="0.1",station_id="musicx-pilot",revision=revision,starts_at=START,
                entries=[dict(track_id=f"song{i}",entry_id=f"play{i}",in_ms=0,out_ms=ms,
                              sha256=sha,overlap_next_ms=4000 if not i else 0,expires_at=None)
                         for i,(ms,sha) in enumerate(zip((240000,270000),hashes))])


class CoreTest(unittest.TestCase):
    def test_contract(self):
        def parse(p):
            return timeline(p,"musicx-pilot",lambda digest:270000)
        p = schedule(["a"*64,"b"*64])
        last = parse(p)[-1]
        self.assertEqual(last["at"],utc_ms("2026-12-22T12:03:56Z"))
        self.assertEqual(last["at"]+last["out_ms"],utc_ms("2026-12-22T12:08:26Z"))
        for change in (dict(schema_version="2"),dict(station_id="unknown"),dict(revision=True),
                       dict(starts_at="2026-12-22"),dict(entries=[])):
            with self.assertRaises(ValueError):
                parse(dict(p,**change))
        for change in (dict(in_ms=-1),dict(out_ms=270001),dict(overlap_next_ms=1),
                       dict(entry_id="play0"),dict(out_ms=4000),dict(out_ms=True)):
            with self.assertRaises(ValueError):
                parse(dict(p,entries=[p["entries"][0],dict(p["entries"][1],**change)]))

    @classmethod
    def setUpClass(cls):
        cls.exe = decoder()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.radio = LocalPlayout(self.root)

    def fixtures(self, count):
        if not self.exe:
            self.skipTest("FFmpeg fehlt")
        # Different synthetic tones, no library files or live state.
        items = []
        for n in range(count):
            pcm = subprocess.check_output([self.exe,"-v","error","-f","lavfi","-i",
                f"sine=frequency={300+n*25}:sample_rate=16000:duration=271","-threads","1",
                "-b:a","32k","-f","mp3","pipe:1"],timeout=25)
            digest = hashlib.sha256(pcm).hexdigest()
            (self.root/(digest+".mp3")).write_bytes(pcm)
            items.append(dict(track_id=f"song{n}",artist=f"artist{n}",sha256=digest))
        return items

    def test_atomic_rejection(self):
        hashes = [item["sha256"] for item in self.fixtures(2)]
        p = schedule(hashes)
        self.assertTrue(self.radio.submit(p))
        self.assertFalse(self.radio.submit(p))
        self.assertEqual(self.radio.take(ZERO)["revision"],1)
        self.assertTrue(self.radio.submit(schedule(hashes,2)))
        with self.assertRaises(ValueError):
            self.radio.submit(p)
        before = self.radio.path.read_bytes()
        with self.assertRaises(ValueError):
            self.radio.submit(dict(p,starts_at="2026-12-22T12:01:00Z"))
        (self.root/(hashes[0]+".mp3")).write_bytes(b"broken")
        with self.assertRaises(ValueError):
            self.radio.submit(schedule(hashes,3))
        self.assertEqual(before,self.radio.path.read_bytes())
        after = LocalPlayout(self.root).take(ZERO+236000)
        self.assertEqual(after["track_id"],"song1")
        self.assertEqual(after["revision"],1)

    def test_offline_48_hours_and_recovery(self):
        items = self.fixtures(9)
        self.radio.approve(items)
        self.radio.block(["song8"])
        hashes = [t["sha256"] for t in items]
        p = schedule(hashes)
        self.radio.submit(p)
        now = ZERO
        for n in range(2):
            current = self.radio.take(now)
            self.assertFalse(current["fallback"])
            now = current["next_at"]
        deadline = now + 48*3600000
        history = ["song0","song1"]
        while now<deadline:
            if len(history)==30:
                self.radio = LocalPlayout(self.root)
                self.assertIsNone(self.radio.take(now-1))
            current = self.radio.take(now)
            self.assertTrue(current["fallback"])
            self.assertEqual(current["sequence"],len(history)+1)
            self.assertNotIn(current["track_id"],history[-6:]+["song8"])
            history.append(current["track_id"])
            now = current["next_at"]
        second = schedule(hashes,2)
        second["starts_at"] = "2026-12-24T12:08:26Z"
        self.radio.submit(second)
        self.assertIsNone(self.radio.take(now-1))
        resumed = self.radio.take(now)
        self.assertTrue(resumed["recovered"])
        self.assertEqual(resumed["revision"],2)
        self.assertIsNone(self.radio.take(now))
        self.assertFalse(self.radio.take(resumed["next_at"])["recovered"])

    def test_expiry_and_no_unapproved_fallback(self):
        items = self.fixtures(2)
        p = schedule([t["sha256"] for t in items])
        p["entries"][0]["expires_at"] = START
        self.radio.submit(p)
        with self.assertRaisesRegex(ValueError,"no authorised"):
            self.radio.take(ZERO)
        self.radio.approve(items)
        self.assertTrue(self.radio.take(ZERO)["fallback"])
        self.radio.block(["song0","song1"])
        with self.assertRaisesRegex(ValueError,"no authorised"):
            self.radio.take(self.radio.state["next"])
