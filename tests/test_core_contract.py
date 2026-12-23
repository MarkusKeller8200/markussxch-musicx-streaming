"""Verify the archived Core example against the local scheduler without audio or network."""
import json
import unittest
from pathlib import Path

from local_playout import timeline, utc_ms


class CoreContractTest(unittest.TestCase):
    def test_published_example(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "sendeplan.json"
        plan = json.loads(path.read_text(encoding="utf-8"))
        durations = {"a" * 64: 240000, "b" * 64: 270000}
        events = timeline(plan, "musicx-pilot", durations.__getitem__)
        self.assertEqual([e["track_id"] for e in events], ["demo-001", "demo-002"])
        self.assertEqual(events[1]["at"], utc_ms("2026-12-22T12:03:56Z"))
        end = events[1]["at"] + events[1]["out_ms"] - events[1]["in_ms"]
        self.assertEqual(end, utc_ms("2026-12-22T12:08:26Z"))
