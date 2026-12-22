import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import telemetry as m


class TelemetryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch.object(m, "DB", Path(folder.name) / "monitor.db"))
        self.enterContext(patch.dict(os.environ, MUSICX_TRUSTED_PROXY="", MUSICX_GEO_CSV=""))

    def test_rates_and_reset(self):
        last = dict(time=10, ticks=[10, 20], net=[0, 0], instance="a")
        row = dict(time=40, ticks=[15, 40], net=[720000, 1440000], instance="a")
        m.rates(row, last)
        self.assertEqual(row["rates"], [192, 384])
        self.assertEqual(row["cpu"], 75)
        for changed in [dict(instance="b"), dict(time=150), dict(net=[-1, 0])]:
            sample = dict(time=40, net=[100, 200], instance="a")
            sample.update(changed)
            m.rates(sample, last)
            self.assertNotIn("rates", sample)

    def test_counters(self):
        with patch.object(m, "docker", side_effect=["abc", "lo: 100 0 0 0 0 0 0 0 200\neth0: 23 0 0 0 0 0 0 0 42"]):
            self.assertEqual(m.counters()["net"], [23, 42])

    def test_sessions_and_tracks(self):
        t = int(time.time())-180
        stream = m.mounts({"icestats": {"source": {"listenurl": "http://localhost/musicx.mp3",
                                                   "listeners": 2, "title": "A"}}})[0]
        for dt, streams in [(0,[stream]), (30,[stream]), (60,[dict(stream, title="B", listeners=5)]),
                            (90,None), (120,[stream])]:
            m.record(dict(time=t+dt, streams=streams))
        data = m.history(1)
        self.assertEqual([s["peak"] for s in data["sessions"]], [2, 5])
        self.assertEqual([s["title"] for s in data["tracks"]], ["A", "B", "A"])
        self.assertIsNone(data["series"][3][3])

    def test_group_locations_without_addresses(self):
        csv = m.DB.with_name("geo.csv")
        csv.write_text("8.8.8.0/24,Test,47.4,8.5", encoding="utf8")
        os.environ["MUSICX_GEO_CSV"] = str(csv)
        headers = {"X-Real-IP": "8.8.8.8"}
        self.assertEqual(m.peer("127.0.0.1", headers), "127.0.0.1")
        os.environ["MUSICX_TRUSTED_PROXY"] = "127.0.0.1"
        self.assertEqual(m.peer("127.0.0.1", headers), "8.8.8.8")
        self.assertIsNone(m.locate("127.0.0.1")[1])
        with m.connection("8.8.8.8"), m.connection("8.8.8.9"):
            data = m.history(1)
            self.assertEqual(data["places"], [["Test", 47.4, 8.5, 2]])
            self.assertNotIn("8.8.8.", json.dumps(data))
        self.assertFalse(m.history(1)["places"])
