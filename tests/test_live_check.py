import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch

import dashboard
import live_check


class StatusTest(unittest.TestCase):
    def test_source_change_breaks_continuity(self):
        rows=[dict(time=i*60,source=s,ms=live_check.TARGET+1000*i) for i,s in enumerate("aaabbaa")]
        result=live_check.summary(rows)
        self.assertEqual(result["source_changes"],2)
        self.assertEqual(result["longest_ok_seconds"],120)
        self.assertFalse(result["passed"])

    def test_managed_resume_and_disarm(self):
        with tempfile.TemporaryDirectory() as tmp, patch("musicx_launcher.HOME",Path(tmp)), \
                patch("rolling.STATE",Path(tmp)/"rolling.json"), patch("live_check.time.time",return_value=1060):
            marker = Path(tmp)/"live_check.watch"
            log = Path(tmp)/"live-check-1000.jsonl"
            sample = dict(engine="MusiCX Adaptive",source="session",ms=live_check.TARGET,index=1)
            marker.write_text(log.name)
            log.write_text(json.dumps(dict(sample,time=1000))+"\n")
            with patch("live_check.measure",return_value=sample):
                live_check.managed(lambda:True)
            self.assertFalse(marker.exists())
            rows = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual(len(rows),2)
            self.assertTrue(rows[1]["resumed"])
            self.assertEqual(live_check.summary(rows)["gaps"],0)
            self.assertEqual(live_check.latest()["resumes"],1)

    def test_crash_keeps_marker_but_long_gap_starts_new_log(self):
        with tempfile.TemporaryDirectory() as tmp, patch("musicx_launcher.HOME", Path(tmp)), \
                patch("rolling.STATE",Path(tmp)/"rolling.json"), patch("live_check.time.time",return_value=1000) as now, \
                patch("live_check.measure",return_value=dict(source="one",ms=123)):
            marker = Path(tmp)/"live_check.watch"
            with self.assertRaises(OSError):
                live_check.managed(unittest.mock.Mock(side_effect=OSError("failure")))
            old = Path(tmp)/marker.read_text()
            original = old.read_bytes()
            now.return_value = 1100
            live_check.managed(lambda:True)
            self.assertEqual(original,old.read_bytes())
            self.assertEqual(live_check.latest()["file"],"live-check-1100.jsonl")
            self.assertFalse(marker.exists())

    def test_recovery_rejects_stale_or_incompatible_log(self):
        with tempfile.TemporaryDirectory() as tmp, patch("rolling.STATE",Path(tmp)/"rolling.json"):
            marker = Path(tmp)/"live_check.watch"
            log = Path(tmp)/"live-check-1000.jsonl"
            first = dict(source="session",ms=123,engine="adaptive")
            marker.write_text(log.name)
            log.write_text(json.dumps(dict(first,time=1000))+"\n")
            self.assertEqual(live_check.resumable(marker,first,1090)[0],log)
            self.assertIsNone(live_check.resumable(marker,first,1091)[0])
            for item in [dict(first,source="new"),dict(first,engine="smart"),dict(first,fallback=True)]:
                self.assertIsNone(live_check.resumable(marker,item,1060)[0])
            log.write_text(log.read_text()+'{"partial":')
            self.assertIsNone(live_check.resumable(marker,first,1060)[0])
            marker.write_text("../live-check-1000.jsonl")
            self.assertIsNone(live_check.resumable(marker,first,1060)[0])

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
