import unittest
from unittest.mock import patch

import mix_benchmark
import mix_profile


class MixProfileTest(unittest.TestCase):
    def test_cpu_windows_and_resident_peak(self):
        profile = mix_profile.Profile()
        profile.last = profile.cpu = 0
        with patch.object(mix_profile, "resident_bytes", side_effect=[None, 8192, 4096]), \
                patch.object(mix_profile.time, "perf_counter", side_effect=[.03, .25, .5]), \
                patch.object(mix_profile.time, "process_time", side_effect=[.01, .125, .1875]):
            profile.tick()
            self.assertIsNone(profile.summary()["process_cpu_peak_pct"])
            profile.tick()
            profile.tick()
        self.assertEqual(profile.summary(), dict(process_cpu_peak_pct=50, cpu_windows=2,
                                                 process_rss_peak_bytes=8192))

    def test_profile_stops_after_error(self):
        with self.assertRaises(ValueError):
            with mix_profile.Profile() as profile:
                raise ValueError()
        self.assertFalse(profile.worker.is_alive())

    def test_equal_length_does_not_hide_shifted_boundary(self):
        def blocks(root, entry, tail, mixer):
            if entry["in_ms"]:
                mixer(None, None)
            yield bytes(entry["frames"]*4)
            return b""

        plan = [dict(in_ms=0, out_ms=1000, overlap_next_ms=0, frames=44101),
                dict(in_ms=1, out_ms=1001, overlap_next_ms=0, frames=44099)]
        with patch.object(mix_benchmark, "pcm", blocks), \
                patch.object(mix_benchmark, "render", return_value=(b"", "test")), \
                patch("pathlib.Path.glob", return_value=[]):
            result = mix_benchmark.compare(mix_benchmark.Path("."), plan, "live")
        self.assertEqual(result["mixes"][0]["offset_frames"], 1)
