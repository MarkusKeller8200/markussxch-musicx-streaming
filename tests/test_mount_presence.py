import unittest
from unittest.mock import patch

import station_read


class MountPresence(unittest.TestCase):
    def snapshot(self, active=None, **metadata):
        main = dict(listenurl="/musicx.mp3", listeners=0, **metadata)
        reserve = dict(listenurl="/smart.mp3", stream_start_iso8601="2026-12-22T22:33:25+0000",
                       title="Reserve", bitrate=192)
        with patch.object(station_read, "sender_active", return_value=active), \
                patch.object(station_read, "installed_services", return_value={}):
            return station_read.snapshot({"icestats": {"source": [main, reserve]}})

    def test_empty_primary_not_masking_reserve(self):
        result = self.snapshot()
        self.assertTrue(result["fallback"])
        self.assertEqual(result["title"], "Reserve")
        self.assertEqual(result["bitrate"], 192)

    def test_active_primary_even_without_listeners(self):
        for metadata in ({"stream_start": "now"}, {"server_type": "audio/mpeg"},
                         {"title": "Primary"}, {"active": True}):
            with self.subTest(metadata=metadata):
                self.assertNotIn("fallback", self.snapshot(**metadata))

    def test_stopped_sender_overrides_cached_metadata(self):
        self.assertTrue(self.snapshot(False, title="Old")["fallback"])
