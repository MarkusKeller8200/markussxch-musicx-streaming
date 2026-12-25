import json
from pathlib import Path
import tempfile
import unittest

import pilot_measure
import pilot_report


def rows(seconds=30, clients=10):
    yield dict(start=True, standalone=True, clients=clients, seconds=seconds, time=0)
    for t in range(0, seconds+1, 10):
        yield dict(time=t, reserve_ms=49*3600000, sender_free=40, mix_ms=180, mix_at=t*1000)
        if t:
            yield dict(time=t, live=True, has_title=True, changed=t%240==20)
            yield dict(time=t, cpu=dict(cpu=30,cpu0=40,cpu1=20), available_kib=400000,
                       free_percent=50, io=dict(read_kib=100,write_kib=10,
                                                rx_bytes=30,tx_bytes=50,oom_kill=0))
    yield dict(time=seconds, completed=True, clients=clients, seconds=seconds,
               audio_ok=True, gaps=0, slowest_kbit_s=192, projected_tb_30_days=.622)


class EnduranceProfile(unittest.TestCase):
    def test_linux_counter_is_optional(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"net").mkdir()
            (root/"net/dev").write_text("")
            for extra, expected in [("", None), ("oom_kill 3", 3)]:
                (root/"vmstat").write_text("pgpgin 10\npgpgout 2\n"+extra)
                self.assertEqual(pilot_measure.counters(root).get("oom_kill"), expected)

    def test_synthetic_full_profiles(self):
        for profile, hours in [("nas72",72),("vps48",48)]:
            result = pilot_report.evaluate(map(json.dumps,rows(hours*3600)),profile)
            self.assertEqual(result["warnings"],[])
            self.assertEqual(result["oom_kills"],0)

    def test_single_listener_is_not_target_load(self):
        result = pilot_report.evaluate(map(json.dumps,rows(clients=1)), "vps48")
        self.assertIn("Weniger als 10 Hörer", result["warnings"])

    def test_incomplete_readings_and_real_counter_delta(self):
        data = list(rows())
        data[4]["io"].pop("oom_kill")
        data[7]["io"]["oom_kill"]=2
        data[7]["cpu"].pop("cpu1")
        data[6]["has_title"]=False
        del data[9]
        result = pilot_report.evaluate(map(json.dumps,data),"nas72")
        self.assertIsNone(result["oom_kills"])
        for warning in ("OOM-Zähler unvollständig", "Prozess wegen Speichermangel beendet",
                        "Einzelkernwerte unvollständig", "Player ohne Live-Titel",
                        "Statusreihe unvollständig"):
            self.assertIn(warning,result["warnings"])

    def test_no_second_title(self):
        result = pilot_report.evaluate(map(json.dumps,rows(10)), "nas72")
        self.assertIn("Kein Titelwechsel belegt",result["warnings"])
