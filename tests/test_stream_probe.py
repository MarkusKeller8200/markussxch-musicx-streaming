import io
import json
import random
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import stream_probe as probe


class ProbeTest(unittest.TestCase):
    def test_stereo_stream_levels(self):
        quiet = [8192,-8192]*20
        loud = [16384,-16384]*20
        self.assertEqual(probe.level_reading(quiet*3,10,2),[-12.0]*3)
        self.assertEqual(probe.level_reading(quiet+loud*2+quiet,10,4),[-12.0,-6.0,-12.0])
        self.assertIsNone(probe.level_reading(quiet*2,10,2))
        self.assertIsNone(probe.level_reading([0]*120,10,2))

    def test_empty_series_is_distinct_from_corrupt_data(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(probe.rolling,"STATE",Path(tmp)/"rolling.json"):
            path = Path(tmp)/"mix-probe-123.jsonl"
            path.touch()
            self.assertIsNone(probe.latest_series())
            with self.assertRaises(ValueError):
                probe.resume_latest()
            path.write_text("{", encoding="utf8")
            with self.assertRaises(ValueError):
                probe.latest_series()

    def test_measure_uses_unwarped_tail(self):
        rng = random.Random(139)
        rate = probe.RATE
        a = rng.choices([-200,200], k=24*rate)
        b = rng.choices([-200,200], k=42*rate)
        plan = dict(mode="swap", end=20, fade=8, start=1, returnSeconds=8, resume=19.25)
        for delta in (-40, 0, 54):
            output = a[:12*rate]+[0]*(18*rate+delta)+b[round(plan["resume"]*rate):]
            details = {}
            self.assertEqual(probe.measure(output,a,b,plan,details),delta/2)
            self.assertEqual(details["tempo_offset_ms"],250)
            self.assertEqual(details["anchors_B"],[19,22])
        plan["tail"] = 7
        self.assertIsNone(probe.measure(output,a,b,plan))
        del plan["tail"]
        del plan["resume"]
        self.assertIsNone(probe.measure(output,a,b,plan))

    def test_actual_plan_must_match_stream_and_both_decks(self):
        ice = dict(adaptive=True,stream_start_iso8601="one",mix={"pair":{"beats":32}})
        plan = dict(ids=["a","b"],mode="swap",barTimes=[0,2,4],stamp="123")
        actual = dict(ice,current={"id":"a"},queue=[{"id":"b"}],engineWindow={"plan":plan})
        with patch.object(probe.dashboard,"live_info",return_value=ice),patch.object(probe,"build_opener") as client:
            def read():
                client.return_value.open.return_value=io.BytesIO(json.dumps(actual).encode())
                return probe.probe_info()["mix"]
            self.assertEqual(read()["pair"]["beats"],8)
            actual["stream_start_iso8601"]="two"
            self.assertFalse(read())
            actual["stream_start_iso8601"]="one"
            plan["ids"][1]="c"
            self.assertFalse(read())
            del actual["engineWindow"]
            self.assertFalse(read())

    def test_resume_latest_uses_recorded_goal_and_rejects_unknown_source(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(probe.rolling,"STATE",Path(tmp)/"rolling.json"), \
             patch.object(probe,"series") as series:
            self.assertIsNone(probe.latest_series())
            path=Path(tmp)/"mix-probe-123.jsonl"
            row=dict(number=1,reliable=True,deck_b_ms=1)
            path.write_text(json.dumps(row))
            with self.assertRaises(ValueError):
                probe.resume_latest()
            row["source"]="start"
            path.write_text(json.dumps(row))
            probe.resume_latest()
            series.assert_called_once_with(10,path.name)
            path.write_text(json.dumps(dict(row,target=4)))
            probe.resume_latest()
            series.assert_called_with(4,path.name)
            path.write_text(json.dumps(dict(row,target=1)))
            with self.assertRaises(ValueError):
                probe.resume_latest()
            self.assertEqual(series.call_count,2)

    def test_resume_preserves_original_and_skips_unassigned_pairs(self):
        info = dict(stream_start_iso8601="start", current={"id":"aa"}, queue=[{"id":"bb"}],
                    mix=dict(pair=dict(fade=4, beats=8, end=160, start=0)))
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(probe.rolling, "STATE", Path(tmp)/"rolling.json"), \
             patch.object(probe.dashboard, "live_info", return_value=info), \
             patch.object(probe.time, "sleep"), \
             patch.object(probe, "capture", side_effect=[probe.PlanChanged(), 20]), \
             patch("builtins.print", wraps=print) as output:
            old = Path(tmp)/"mix-probe-1.jsonl"
            raw = json.dumps(dict(number=1, deck_b_ms=-10, reliable=True))
            old.write_text(raw)
            probe.series(2, old.name, "start")
            self.assertEqual(old.read_text(), raw)
            new = next(p for p in Path(tmp).glob("*.jsonl") if p != old)
            rows, source = probe.previous(new.name, 3)
            self.assertEqual(source, "start")
            self.assertEqual([r["deck_b_ms"] for r in rows], [-10, 20])
            self.assertEqual(rows[-1]["resumed_from"], old.name)
            self.assertEqual(json.loads(output.call_args.args[0])["median_ms"], 5)

    def test_reject_bad_resume_before_creating_log(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(probe.rolling, "STATE", Path(tmp)/"rolling.json"), \
             patch.object(probe.dashboard, "live_info", return_value={"stream_start_iso8601":"new"}):
            old = Path(tmp)/"mix-probe-1.jsonl"
            row = dict(number=1, deck_b_ms=0, reliable=True, source="old")
            for change in (dict(number=2), dict(reliable=False), dict(deck_b_ms=True),
                           dict(source=None), dict(deck_b_ms=float("nan"))):
                old.write_text(json.dumps(dict(row, **change)))
                with self.assertRaises(ValueError):
                    probe.previous(old.name, 2)
            old.write_text(json.dumps(row))
            with self.assertRaises(ValueError):
                probe.previous("../"+old.name, 2)
            with self.assertRaises(ValueError):
                probe.previous(old.name, 1)
            with self.assertRaisesRegex(ValueError, "Quelle"):
                probe.series(2, old.name, "new")
            self.assertEqual(list(Path(tmp).glob("*.jsonl")), [old])

    def test_adaptive_timing_survives_log_and_dashboard(self):
        timing=dict(barTimes=[0,2,4],sourceBars=[0,2.03,4.05],point=2.01,returnSeconds=16,tail=18)
        phase=dict(measured=[0,-5,None,4,6],bpm=[120,122])
        pair=dict(timing,**phase,mode="swap",fade=4,beats=8,start=.2,end=160,stamp="123",titles=["private"])
        info=dict(adaptive=True,stream_start_iso8601="source",current=dict(id="aa",bpm=120),
                  queue=[dict(id="bb")],mix=dict(pair=pair))
        with tempfile.TemporaryDirectory() as tmp, patch.object(probe.rolling,"STATE",Path(tmp)/"rolling.json"), \
             patch.object(probe,"probe_info",return_value=info),patch.object(probe,"capture",return_value=None), \
             patch.object(probe.time,"sleep"),patch("builtins.print",wraps=print):
            probe.series(1)
            log=next(Path(tmp).glob("mix-probe-*"))
            row=json.loads(log.read_text())
            self.assertEqual(row["timing"], timing)
            self.assertEqual(row["beatPhase"],phase)
            self.assertEqual(probe.smartmix.last_probe()["beatPhase"],phase)
            self.assertNotIn("private",log.read_text())
            self.assertEqual(probe.smartmix.last_probe()["timing"],timing)
            for changes in ({"point":5},{"barTimes":[0,0,4]},{"tail":120},{"returnSeconds":0},
                            {"sourceBars":[0,True,4]},{"sourceBars":[0,4]},{"sourceBars":[0,3,4]}):
                row["timing"]=dict(timing,**changes)
                log.write_text(json.dumps(row)+"\n")
                self.assertNotIn("timing",probe.smartmix.last_probe())

    def test_series(self):
        info = dict(stream_start_iso8601="source",current=dict(id="aa",bpm=127,title="private"),
                    queue=[dict(id="bb")],mix=dict(pair=dict(fade=15,beats=32,end=160,start=.2)))
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(probe.rolling,"STATE",Path(tmp)/"rolling.json"), \
             patch.object(probe.dashboard,"live_info",side_effect=[dict(info,mix={}),info,info]), \
             patch.object(probe.time,"sleep"),patch.object(probe,"capture",side_effect=[None,23]), \
             patch("builtins.print",wraps=print) as output:
            probe.series(2)
            self.assertIn('"median_ms": 23',output.call_args.args[0])
            log = next(Path(tmp).glob("mix-probe-*")).read_text()
            self.assertNotIn("private",log)
            self.assertEqual(probe.smartmix.last_probe()["transition"],["aa","bb",160,.2,15])
            self.assertEqual(len(log.splitlines()),2)

    def test_decoder_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp)/"DJOID/resources/python_executable/kopf/_internal/ffmpeg.exe"
            binary.parent.mkdir(parents=True)
            binary.touch()
            with patch.object(probe.sys,"platform","win32"), \
                 patch.dict(probe.os.environ,ProgramFiles=tmp,MUSICX_FFMPEG=""), \
                 patch.object(probe.shutil,"which",return_value="WindowsApps/ffmpeg.exe"):
                self.assertEqual(probe.decoder(),str(binary))
                probe.os.environ["MUSICX_FFMPEG"] = "custom.exe"
                self.assertEqual(probe.decoder(),"custom.exe")

    def test_stage_errors(self):
        with patch.object(probe.dashboard,"live_info",side_effect=PermissionError(13,"denied")):
            with self.assertRaisesRegex(ValueError,"Icecast-Status: PermissionError"):
                probe.capture()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"Musikdatei A"):
                probe.source_audio(Path(tmp),"a","A")
            (Path(tmp)/"a.mp3").write_bytes(b"data")
            with patch.object(probe,"decode",side_effect=OSError(13,"denied")):
                with self.assertRaisesRegex(ValueError,"FFmpeg Deck A"):
                    probe.source_audio(Path(tmp),"a","A")

    def test_signed_offsets(self):
        r = random.Random(68)
        rate = probe.RATE
        a, b = [[r.randrange(-900,900) for _ in range(rate*24)] for _ in range(2)]
        pair = dict(start=.5,end=16,fade=6)
        for ms in (-75,0,20,40):
            start = rate*10 + ms*2
            out = [0]*150 + a[:start] + b[rate//2:]
            self.assertEqual(probe.measure(out,a,b,pair), ms)
        self.assertIsNone(probe.measure(out[:11*rate],a,b,pair))
        details = {}
        with patch.object(probe,"stream_levels",return_value=[-12,-6,-12]) as levels:
            self.assertEqual(probe.measure(out,a,b,pair,details,encoded=b"mp3"),40)
            levels.assert_called_once_with(b"mp3",10.075,6)
            self.assertEqual(details["streamDbfs"],[-12,-6,-12])
        with patch.object(probe,"stream_levels",side_effect=OSError):
            self.assertEqual(probe.measure(out,a,b,pair,{},encoded=b"mp3"),40)

    def test_backup_anchors_outside_fade(self):
        rng = random.Random(100)
        rate = probe.RATE
        a, b = [[rng.randrange(-900,900) for _ in range(rate*25)] for _ in range(2)]
        a[10*rate:12*rate] = [0]*probe.WINDOW
        b[7*rate:9*rate] = [0]*probe.WINDOW
        start = 13*rate+40
        details = {}
        offset = probe.measure(a[:start]+b, a, b, dict(start=0,end=19,fade=6), details)
        self.assertEqual(offset, 20)
        self.assertEqual(details, {"anchors_A": [-6,-9], "anchors_B": [10,13]})

    def test_reject_conflicting_anchors_and_silence(self):
        signal = [0]*(probe.RATE*25)
        pair = dict(start=0,end=19,fade=6)
        details = {}
        with patch.object(probe, "locate", side_effect=[0, 3*probe.RATE+11]) as locate:
            self.assertIsNone(probe.measure(signal, signal, signal, pair, details))
            self.assertEqual(locate.call_count, 2)
            self.assertIn("5 ms", details["reason"])
        self.assertIsNone(probe.measure(signal, signal, signal, pair, details))
        self.assertIn("Deck A: zu wenige", details["reason"])

    def test_ambiguous(self):
        signal = [100,-100]*(probe.WINDOW//2)
        self.assertIsNone(probe.locate(signal*2,signal))
        self.assertIsNone(probe.locate(signal,[0]*probe.WINDOW))

    def test_no_mix(self):
        with patch.object(probe.dashboard,"live_info",return_value={"mix":{}}):
            with self.assertRaises(ValueError):
                probe.capture()

    def test_ring_buffer(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"radio-test"
            folder.mkdir()
            for uid in ("a", "b"):
                (folder/(uid+".mp3")).write_bytes(uid.encode())
            pair = dict(next="/music/b.mp3",beats=16)
            info = dict(mix=dict(pair=pair),queue=[dict(id="b")],current=dict(id="a"),
                        stream_start_iso8601="source",bitrate=192)
            nxt = dict(info,current=dict(id="b"))
            audio = io.BytesIO(bytes(120*24000))
            with patch.object(probe.rolling,"STATE",Path(tmp)/"rolling.json"), \
                 patch.object(probe.rolling,"load",return_value=dict(folder=str(folder))), \
                 patch.object(probe.dashboard,"live_info",side_effect=[info]*43+[nxt,nxt]), \
                 patch.object(probe.dashboard,"upstream",return_value=audio), \
                 patch.object(probe,"decode",side_effect=lambda v:v), \
                 patch.object(probe,"measure",return_value=20) as measure:
                self.assertEqual(probe.capture(),20)
                self.assertEqual(len(measure.call_args.args[0]),112*24000)
