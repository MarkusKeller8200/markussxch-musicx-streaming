"""Offline integration test with separate Core and sender stores and synthetic tones."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from local_playout import utc_ms
from radio_files import decoder
from station_api import Core, digest, encode
from station_node import Sender, pcm


@unittest.skipUnless(decoder(), "FFmpeg unavailable")
class RejoinTest(unittest.TestCase):
    def test_short_plan_lost_ack_and_recovery(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        keys = {role: str(i)*48 for i, role in enumerate(("admin", "sender", "worker"))}
        (root/"core").mkdir()
        (root/"sender").mkdir()
        core = Core(root/"core", "demo", keys)
        address = "/v1/stations/demo"
        start = "2026-12-25T12:00:00Z"

        def call(method, path, data=b"", role="sender"):
            code, body = core.dispatch(method, path, "Bearer "+keys[role], data)
            self.assertEqual(code, 200, path)
            return body

        def tone(hz):
            return subprocess.check_output([
                decoder(), "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                f"sine=frequency={hz}:duration=3", "-b:a", "192k", "-f", "mp3", "pipe:1"
            ], timeout=15)

        def track(name, hz):
            data = tone(hz)
            sha = digest(data)
            call("PUT", "/v1/media/"+sha, data, "worker")
            return dict(entry_id=name, track_id=name, sha256=sha, in_ms=0,
                        out_ms=2000, overlap_next_ms=0, expires_at=None)

        def plan(revision, entries):
            return dict(schema_version="0.1", station_id="demo", revision=revision,
                        starts_at=start, entries=entries)

        def history():
            return json.loads(call("GET", address+"/events", role="admin"))

        a, b = track("first", 320), track("second", 540)
        call("PUT", address+"/plans/latest", encode(plan(1, [a, b])), "admin")
        node = Sender(root/"sender", "demo", call)
        self.assertTrue(node.sync())
        self.assertEqual(history(), [])
        reserve = tone(800)
        (node.root/(digest(reserve)+".mp3")).write_bytes(reserve)
        node.radio.approve([dict(track_id="backup", artist="reserve", sha256=digest(reserve))])

        def offline(*args):
            raise OSError("controller disconnected")

        node.fetch = offline
        now = utc_ms(start)
        for expected in ("first", "second", "backup"):
            entry = node.take(now)
            self.assertEqual(entry["track_id"], expected)
            audio = b"".join(pcm(node.root, entry))
            self.assertTrue(any(audio))
            now = entry["next_at"]
        self.assertEqual(history(), [])

        def lost_ack(*args):
            call(*args)
            raise OSError("acknowledgement lost")

        node.fetch = lost_ack
        with self.assertRaises(OSError):
            node.sync()
        self.assertEqual(len(history()), 1)
        node = Sender(root/"sender", "demo", call)
        self.assertIsNone(node.take(now-1))
        self.assertFalse(node.sync())
        self.assertEqual([r["track_id"] for r in history()], ["backup", "second", "first"])

        c = track("return", 670)
        update = plan(2, [c])
        from datetime import datetime, timezone
        update["starts_at"] = datetime.fromtimestamp(now/1000, timezone.utc).isoformat(timespec="milliseconds")
        call("PUT", address+"/plans/latest", encode(update), "admin")
        node.fetch = lambda method, path, *args: b"partial" if "/media/" in path else call(method, path, *args)
        with self.assertRaises(ValueError):
            node.sync()
        self.assertIsNone(node.radio.state["pending"])
        node.fetch = call
        self.assertTrue(node.sync())
        entry = node.take(now)
        self.assertTrue(entry["recovered"])
        self.assertEqual(entry["track_id"], "return")
        self.assertIsNone(node.take(now))
        self.assertFalse(node.sync())
        self.assertEqual([e["type"] for e in history()], ["recovered", "fallback", "started", "started"])
        self.assertEqual(len({e["event_id"] for e in history()}), 4)
