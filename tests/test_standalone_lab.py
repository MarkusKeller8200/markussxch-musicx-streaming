import array
import json
import station_node
import station_read
import os
from unittest.mock import patch
import pilot_fixture
import tempfile
from station_api import Core
from station_node import Sender
import unittest
from pathlib import Path
import subprocess
import pilot_measure
import pilot_report
import publish_plan


class LabTest(unittest.TestCase):
    def test_reserve_includes_cues(self):
        item=dict(in_ms=5000,out_ms=30000,overlap_next_ms=4000)
        entries,ms=publish_plan.schedule([item])
        self.assertEqual(ms,sum(e["out_ms"]-e["in_ms"]-e["overlap_next_ms"] for e in entries))
        self.assertGreaterEqual(ms,49*3600000)
        self.assertEqual(entries[-1]["overlap_next_ms"],0)
        self.assertEqual(item["overlap_next_ms"],4000)
        with self.assertRaisesRegex(ValueError,"reserve"):
            publish_plan.schedule([dict(item,out_ms=10000)])

    def test_adaptive_stereo(self):
        def mix(left,right):
            return array.array("h",station_node.crossfade(array.array("h",left),array.array("h",right)))
        same=[30000,-30000]*101
        self.assertEqual(list(mix(same,same)),same)
        different=mix([20000,0]*101,[0,20000]*101)
        self.assertEqual(list(different[:2]),[20000,0])
        self.assertEqual(list(different[-2:]),[0,20000])
        self.assertAlmostEqual(sum(v*v for v in different[100:102]),20000**2,delta=50000)
        with self.assertRaises(ValueError):
            mix([1,2],[1])

    @unittest.skipUnless(pilot_fixture.decoder(),"requires FFmpeg")
    def test_fixture_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            fixtures=root/"tones"
            pilot_fixture.generate(fixtures)
            with self.assertRaises(FileExistsError):
                pilot_fixture.generate(fixtures)
            keys={r:str(i)*48 for i,r in enumerate(("admin","sender","worker"))}
            (root/"core").mkdir()
            (root/"sender").mkdir()
            core=Core(root/"core","local",keys)
            sent=[]
            def fetch(method,path,body=None,role="sender"):
                if path.startswith("/v1/tracks/") or (path.startswith("/v1/uploads/") and "chunk" in json.loads(body)):
                    sent.append(path)
                code,result=core.dispatch(method,path,"Bearer "+keys[role],body or b"")
                self.assertEqual(code,200)
                return result
            with patch.dict("os.environ",{"MXT_STATION":"local","MXT_JOBS":str(root/"jobs"),"MXT_KIB_S":"0"}):
                publish_plan.publish(fixtures/"music",fetch)
                self.assertTrue(sent)
                sent.clear()
                plan=publish_plan.publish(fixtures/"music",fetch)
                self.assertEqual(sent,[])
            node=Sender(root/"sender","local",fetch)
            self.assertTrue(node.sync())
            now=station_node.timeline(plan,"local",lambda _:10**9)[0]["at"]
            first=node.take(now)
            self.assertGreaterEqual(node.reserve_ms(),49*3600000)
            self.assertEqual(first["artist"],"Pilot")

    @unittest.skipUnless(os.name=="posix","Linux Compose volumes")
    def test_stale_mount(self):
        payload={"icestats":{"source":[{"listenurl":"http://localhost/musicx.mp3"},
                                       {"listenurl":"http://localhost/smart.mp3"}]}}
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"MXT_STATUS":str(Path(folder)/"status.json")}):
            with station_node.source_lock(Path(folder)):
                self.assertNotIn("fallback",station_read.snapshot(payload))
            self.assertTrue(station_read.snapshot(payload)["fallback"])
            with station_node.source_lock(Path(folder)):
                self.assertNotIn("fallback",station_read.snapshot(payload))

    def test_each_listener(self):
        report=pilot_measure.summary([(240000,0,.2,b"")]*9+[(120000,0,.2,b"")],10,[2,70])
        self.assertFalse(report["audio_ok"])
        self.assertEqual(report["slowest_kbit_s"],96)

    def test_report(self):
        rows=[dict(time=0,start=True,clients=1,seconds=10,standalone=True),
              dict(reserve_ms=49*3600000,sender_free=40),
              dict(reserve_ms=48*3600000,sender_free=30),
              dict(time=10,free_percent=45,cpu=dict(cpu=75,cpu0=92),available_kib=10000,
                   io=dict(read_kib=1,write_kib=2,rx_bytes=3,tx_bytes=4)),
              dict(time=10,completed=True,**pilot_measure.summary([(240000,0,.1,b"")],10,[75]))]
        def run(records):
            return pilot_report.evaluate(map(json.dumps,records))
        self.assertEqual(run(rows)["warnings"],[])
        self.assertEqual(run(rows)["core_max"],92)
        self.assertEqual(run(rows)["cpu_max"],75)
        self.assertIn("Messlücke",run(rows[:3]+[dict(rows[3],time=100)]+rows[4:])["warnings"])
        with self.assertRaises(ValueError):
            run(rows[:-1])
        with self.assertRaises(ValueError):
            run(rows+rows)
        rows[3].update(free_percent=19,cpu=dict(cpu=76))
        rows[2]["station_missing"]=True
        self.assertEqual(len(run(rows)["warnings"]),3)

    def test_sendemonitor(self):
        root=Path(__file__).resolve().parents[1]
        subprocess.run(["node","-e", """
const assert=require("node:assert/strict");
const fields={};
const document={getElementById:id=>fields[id]??={dataset:{}}};
const source=require("fs").readFileSync("dashboard/standalone.js","utf8");
const paint=new Function("document",source.slice(0,source.indexOf("async function refresh"))+";return paint")(document);
const services={sender:"Test",next_at:2000,mode:"started",reserve_ms:49*3600000,free_percent:18};
paint({live:true,services,title:"Test"},1000);
assert.equal(fields.reserve.textContent,"49 h 0 min");
assert.match(fields.note.textContent,/20 %/);
paint({live:true,services},18000);
assert.equal(fields.reserve.textContent,"–");
paint({live:true,services,fallback:true},1000);
assert.equal(fields.signal.textContent,"Ersatzprogramm");
assert.equal(fields.buffer.value,0);
"""],cwd=root,check=True)


class SetBoundaryTests(unittest.TestCase):
    def test_set_then_auto(self):
        from local_playout import LocalPlayout, utc_ms
        catalog = {k:dict(track_id=k,sha256=k*64,in_ms=0,out_ms=24000,overlap_next_ms=4000)
                   for k in "abc"}
        order = ["a","b","a"]
        block = dict(format="musicx-set-1",starts_at="2026-12-25T17:00:00.000Z",
                     tracks=[dict(id=k,in_ms=125,out_ms=20125,overlap_next_ms=3500 if i<2 else 0)
                             for i,k in enumerate(order)])
        sequence = [dict(t,in_ms=500) for t in catalog.values()]
        entries, length = publish_plan.with_set(block,catalog,sequence,120000)
        self.assertEqual([t["track_id"] for t in entries[:4]],order+["b"])
        self.assertEqual(entries[3]["in_ms"],0)
        self.assertEqual(sequence[1]["in_ms"],500)
        self.assertEqual(length,sum(t["out_ms"]-t["in_ms"]-t["overlap_next_ms"] for t in entries))
        with tempfile.TemporaryDirectory() as folder:
            radio=LocalPlayout(Path(folder),"local")
            with patch.object(radio,"duration",return_value=24000):
                radio.submit(dict(schema_version="0.1",station_id="local",revision=1,
                                  starts_at=block["starts_at"],entries=entries))
                at=utc_ms(block["starts_at"])
                for delta,uid in zip([0,16500,33000,53000],order+["b"]):
                    self.assertEqual(radio.take(at+delta)["track_id"],uid)
                    self.assertFalse(radio.state["fallback"])
        for change in ({"id":"unknown"},{"out_ms":25000},{"overlap_next_ms":16000}):
            with self.assertRaises(ValueError):
                publish_plan.with_set(dict(block,tracks=[dict(block["tracks"][0],**change)]),catalog,sequence,120000)
