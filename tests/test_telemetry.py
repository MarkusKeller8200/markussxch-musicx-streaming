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

    def test_core_topology(self):
        rows = ["processor: %d\nphysical id: %d\ncore id: 0" % (i, i // 2)
                for i in range(4)]
        cpuinfo = "\n\n".join(rows)
        self.assertEqual(m.linux_cores(cpuinfo, 4), 2)
        self.assertIsNone(m.linux_cores(cpuinfo, 5))
        self.assertIsNone(m.linux_cores(cpuinfo.replace("core id: 0", "core id: -1", 1), 4))
        self.assertIsNone(m.linux_cores("processor: 0", 1))

    def test_reserved_space_is_not_available(self):
        with patch.object(m.shutil, "disk_usage") as usage:
            usage.return_value.total = 100
            usage.return_value.used = 60
            usage.return_value.free = 35
            row = m.host()
            self.assertEqual((row["capacity"], row["disk"], row["diskFree"]), (100, 60, 35))
            usage.side_effect = OSError
            self.assertNotIn("diskFree", m.host())

    def test_separate_storage(self):
        root = m.DB.parent
        (root / "app.py").write_bytes(b"123")
        (root / "radio-test").mkdir()
        (root / "radio-test" / "sample.mp3").write_bytes(b"12345")
        with patch.object(m, "ROOT", root), patch.object(m, "docker", side_effect=[
                "abc def", "/icecast 17\n/liquidsoap 21"]), patch.object(
                m.music_library, "load", return_value={"tracks": [{"size": 41}, {"size": 1}]}):
            self.assertEqual(m.storage(), dict(app=3, media=42, buffer=5,
                                              containers={"icecast": 17, "liquidsoap": 21}))

    def test_admin_settings_survive_invalid_changes(self):
        expected = dict(limitGB=12.5, mode="down", source="host")
        with m.database() as db:
            m.preferences(db, expected)
            for change in [dict(mode="other"), dict(source="invalid"), dict(limitGB=True),
                           dict(limitGB=float("nan")), dict(limitGB=100000001), dict(extra=True)]:
                with self.assertRaises(ValueError):
                    m.preferences(db, {**expected, **change})
        with m.database() as db:
            self.assertEqual(m.preferences(db), expected)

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

    def test_monthly_budget_and_backfill(self):
        start = int(m.datetime.now().replace(day=1,hour=0,minute=0,second=0,microsecond=0).timestamp())
        def sample(dt, n):
            return dict(time=start+dt, streams=[], instance="radio", net=[n, 2*n],
                        wan=[3*n, 4*n], nic="eth0", boot="boot")
        with m.database() as db:
            for row in (sample(-15, 0), sample(15, 100)):
                db.execute("INSERT INTO samples VALUES(?,?)", (row["time"], json.dumps(row)))
        m.record(sample(45, 200))
        m.record(sample(45, 200))
        with m.database() as db:
            month=m.traffic_report(db,1,start+45)["month"]
            self.assertEqual((month["down"], month["up"], month["seconds"]), (150,300,45))
            m.preferences(db, dict(limitGB=20.5, source="host", mode="up"))
        with m.database() as db:
            report=m.traffic_report(db,1,start+45)
            self.assertEqual(report["month"]["up"],600)
            self.assertEqual(report["settings"]["limitGB"],20.5)
        m.record(sample(9*m.DAY, 999999))
        with m.database() as db:
            report=m.traffic_report(db,1,start+9*m.DAY)
            self.assertEqual(report["month"]["up"],600)
            self.assertEqual(report["period"]["seconds"],0)
        m.record(sample(41*m.DAY, 999999))
        with m.database() as db:
            report=m.traffic_report(db,1,start+41*m.DAY)
            self.assertEqual(report["month"]["up"],0)
            self.assertEqual(report["total"]["up"],800)

    def test_invalid_budget_and_resets(self):
        with m.database() as db:
            for invalid in (-1,True,None,"10",float("nan")):
                with self.assertRaises(ValueError):
                    m.preferences(db,dict(limitGB=invalid,source="icecast",mode="both"))
            base=dict(time=10,net=[100,100],instance="one")
            m.add_intervals(db,[base,dict(base,time=40,net=[1,1]),
                                dict(base,time=70,instance="two"),dict(base,time=700,instance="two")])
            self.assertEqual(m.traffic_totals(db,"icecast",0,800)["seconds"],0)

    def test_linux_uplink(self):
        with patch.dict(os.environ,MUSICX_WAN="ens3"), patch.object(Path,"exists",return_value=True), \
             patch.object(Path,"read_text",side_effect=["docker0: 100 0 0 0 0 0 0 0 90\nens3: 27 0 0 0 0 0 0 0 42","abc"]):
            self.assertEqual(m.uplink(),dict(wan=[27,42],nic="ens3",boot="abc"))

    def test_audience_by_period_and_probe_cleanup(self):
        now = int(time.time())
        with patch.object(m.time, "time", return_value=now-7200):
            with m.connection("127.0.0.1"), m.connection("127.0.0.1"):
                m.record(dict(time=now-7200, streams=[]))
        with patch.object(m.time, "time", return_value=now):
            with m.connection("127.0.0.1"), m.connection(probe=True):
                m.record(dict(time=now, streams=[]))
                short = m.history(1)
                self.assertEqual(short["audience"]["player"]["peak"], 1)
                self.assertEqual(short["audience"]["probes"]["latest"], 1)
                self.assertEqual(len(short["places"]), 1)
                self.assertEqual(m.history(24)["audience"]["player"]["mean"], 1.5)
            m.record(dict(time=now, streams=[]))
            self.assertEqual(m.history(1)["audience"]["probes"]["latest"], 0)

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

    def test_restart_and_range_do_not_create_false_title_changes(self):
        now = int(time.time())
        stream = dict(path="/musicx.mp3", start="source1", title="A", name="Station", listeners=2)
        with patch.object(m.time, "time", return_value=now):
            for age, streams in [(3610, [stream]), (3580, [stream]), (3550, None),
                                 (3400, [stream]), (3370, [dict(stream, title="B")]),
                                 (3340, [dict(stream, start="source2", title="B")])]:
                m.record(dict(time=now-age, streams=streams))
            data = m.history(1)
            self.assertEqual([t["title"] for t in data["tracks"]], ["B", "B"])
            self.assertEqual(len(data["series"]), 5)
            self.assertEqual(data["sessions"][-1]["begin"], now-3580)
            self.assertEqual(len(m.history(24)["tracks"]), 3)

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
