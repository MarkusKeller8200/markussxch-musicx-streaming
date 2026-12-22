import unittest
from unittest.mock import patch

import dashboard
import live_check


class StatusTest(unittest.TestCase):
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
