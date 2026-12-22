import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch

import dashboard
import live_check


class StatusTest(unittest.TestCase):
    def test_adaptive_and_backup_are_separate(self):
        info = dict(live=True, mix={"pair": {}}, server_name="MusiCX Adaptive",
                    stream_start_iso8601="start", rotation={"ms":live_check.TARGET}, radio={"index":0})
        with patch("dashboard.live_info", return_value=info):
            a = live_check.measure()
            info.update(server_name="MusiCX Smart", fallback=True)
            b = live_check.measure()
        report = live_check.summary([dict(a,time=0),dict(b,time=60)])
        self.assertEqual((report["sources"],report["fallback"]), (2,1))
        self.assertFalse(report["passed"])

    def test_latest_ignores_old_process_and_unfinished_line(self):
        with tempfile.TemporaryDirectory() as tmp, patch("rolling.STATE", Path(tmp)/"rolling.json"), \
                patch("live_check.time.time", return_value=1150):
            self.assertEqual(live_check.latest()["state"], "absent")
            log = Path(tmp)/"live-check-1000.jsonl"
            log.write_text('{"time":1000}\n')
            self.assertEqual(live_check.latest()["state"], "stale")
            newer = Path(tmp)/"live-check-1100.jsonl"
            newer.write_text('{"time":1100}\n')
            self.assertEqual(live_check.latest()["state"], "missing")
            newer.write_text(json.dumps(dict(time=1100,source="x",ms=123))+'\n{"time":')
            log.write_text('{"time":1140}\n')
            self.assertEqual(live_check.latest()["state"], "running")
            self.assertEqual(live_check.latest()["samples"], 1)

    def test_missing_status_is_not_a_mount_failure(self):
        with patch("dashboard.live_info", side_effect=TimeoutError):
            self.assertEqual(live_check.measure(), {"reason": "status_error"})
            self.assertFalse(live_check.sample())
        with patch("dashboard.live_info", return_value={"live": False}):
            self.assertEqual(live_check.measure(), {"reason": "mount_missing"})

    def test_artist_only_must_not_advance_rotation(self):
        source = dict(listenurl=dashboard.MOUNT, title="Band &#350;", server_name="MusiCX Smart",
                      stream_start_iso8601="one")
        tracks = [dict(title="Song A", artist="Band Ş", ms=120000)]
        with patch("rolling.load", return_value=dict(tracks=tracks, mode="auto")):
            status = dashboard.snapshot({"icestats": {"source": source}})
        self.assertNotIn("current", status)
        with patch("dashboard.live_info", return_value=status):
            row = live_check.measure()
            self.assertFalse(live_check.sample())
        self.assertEqual(row, dict(reason="title_unmatched", mount_start="one"))
        stats = live_check.summary([dict(time=0), dict(row, time=60)])
        self.assertEqual(stats["reasons"], {"unknown": 1, "title_unmatched": 1})
        self.assertEqual(stats["missing"], 2)
        self.assertFalse(stats["passed"])

    def test_encoded_title_and_unavailable_rotation(self):
        source = dict(listenurl=dashboard.MOUNT, title="Band - A &amp; B", server_name="MusiCX Radio")
        payload = {"icestats": {"source": source}}
        tracks = [dict(title="A & B", ms=120000)]
        with patch("rolling.load", return_value=dict(tracks=tracks, mode="auto")):
            self.assertEqual(dashboard.snapshot(payload)["current"], tracks[0])
        with patch("rolling.load", side_effect=OSError):
            self.assertEqual(dashboard.snapshot(payload)["rotation_error"], "rotation_unavailable")

    def test_complete_sample_and_missing_mix(self):
        info = dict(live=True, mix={}, stream_start_iso8601="one", rotation={"ms": 123}, radio={"index": 1})
        with patch("dashboard.live_info", return_value=info):
            self.assertEqual(live_check.measure()["reason"], "mix_missing")
            info["mix"] = {"pair": {}}
            self.assertEqual(live_check.sample(), dict(source="one", ms=123, index=1))
