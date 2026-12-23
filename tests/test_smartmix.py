import base64
import json
import dj_tags
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import smartmix as m
from test_rolling import choose


class SmartTest(unittest.TestCase):

    def test_envelope_uses_probe_decoder_unless_explicit(self):
        with patch("stream_probe.decoder",return_value="bundled.exe") as resolve, \
                patch.object(m.subprocess,"run") as run:
            run.return_value.stdout = bytes(160)
            self.assertEqual(m.envelope(Path("test.mp3")),([0],[0]))
            self.assertEqual(run.call_args.args[0][0],"bundled.exe")
            m.envelope(Path("test.mp3"),decoder="custom.exe")
            self.assertEqual(run.call_args.args[0][0],"custom.exe")
            resolve.assert_called_once_with()
            resolve.return_value = None
            with self.assertRaisesRegex(OSError,"FFmpeg fehlt"):
                m.envelope(Path("test.mp3"))
            self.assertEqual(run.call_count,2)
    def test_legacy_timing_requires_exact_renderer_plan(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(m.rolling, "STATE", Path(folder)/"state"):
            timing=dict(barTimes=[0,2,4],sourceBars=[0,2.03,4.05],point=2,returnSeconds=16,tail=18)
            phase=dict(measured=[-6,-5,-4,-2,-1],bpm=[127,129])
            plan=dict(timing,**phase,event="plan",stamp="123",ids=["aa","bb"],end=120,start=1,fade=4,mode="swap")
            row=dict(number=1,deck_b_ms=0,reliable=True,mode="swap",engine="adaptive",
                     transition=["aa","bb",120,1,4],plan_stamp="123")
            log=Path(folder)/"mix-probe-123.jsonl"
            log.write_text(json.dumps(row))
            channel=Path(folder)/"test-channel.jsonl"
            channel.write_text(json.dumps(plan)+"\n{")
            self.assertEqual(m.probe_history()[0]["timing"],timing)
            self.assertEqual(m.probe_history()[0]["beatPhase"],phase)
            self.assertEqual(m.probe_history()[0]["plan_stamp"],"123")
            self.assertNotIn("timing",m.last_probe())
            for change in ({"ids":["bb","aa"]},{"stamp":"124"},{"mode":"blend"},{"start":1.1},{"fade":3}):
                channel.write_text(json.dumps(dict(plan,**change)))
                self.assertNotIn("timing",m.probe_history()[0])
                self.assertNotIn("beatPhase",m.probe_history()[0])
            self.assertEqual(json.loads(log.read_text()),row)

    def test_phase_rejects_bad_samples_and_never_exposes_extra_fields(self):
        for points in ([], [1,2,3,4,True], [0,0,0,0,501], [None]*6):
            self.assertIsNone(m.probe_phase(dict(measured=points)))
        samples=[None,1,2,None,0]
        self.assertEqual(m.probe_phase(dict(measured=samples,bpm=["private",122],titles=["private"])),
                         {"measured":samples})

    def test_history_exposes_only_valid_mix_fields_and_clears_for_new_series(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(m.rolling, "STATE", Path(folder)/"state"):
            row = dict(number=1, reliable=True, deck_b_ms=0, mode="swap", bpm=128.5, beats=32)
            other = dict(number=2, reliable=False, deck_b_ms=None)
            log = Path(folder)/"mix-probe-123.jsonl"
            log.write_text(json.dumps(dict(row, title="private"))+"\n"+
                           json.dumps(dict(other, mode="private", bpm=True, beats=0))+"\n")
            self.assertEqual(m.probe_history(), [row, other])
            (Path(folder)/"mix-probe-124.jsonl").touch()
            self.assertEqual(m.probe_history(), [])

    def test_probe_reads_only_timing_and_ignores_partial_last_row(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(m.rolling, "STATE", Path(folder)/"state"):
            self.assertIsNone(m.last_probe())
            log = Path(folder)/"mix-probe-123.jsonl"
            log.write_text('{"number":2,"deck_b_ms":-3,"reliable":true,"extra":"private"}\n{"number":')
            self.assertEqual(m.last_probe(), dict(number=2, deck_b_ms=-3, reliable=True))
            log.write_text('{"number":3,"deck_b_ms":null,"reliable":false}\n')
            self.assertEqual(m.last_probe(), dict(number=3, deck_b_ms=None, reliable=False))

    def test_history_limits_fields_and_handles_partial_writes(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(m.rolling, "STATE", Path(folder)/"state"):
            log = Path(folder)/"mix-probe-124.jsonl"
            log.write_text('{"number":1,"target":10,"deck_b_ms":0,"reliable":true,"title":"private"}\n'
                           '{"number":2,"deck_b_ms":null,"reliable":false,"resumed_from":"private"}\n'
                           '{"number":3')
            self.assertEqual(m.probe_history(), [
                dict(number=1, target=10, deck_b_ms=0, reliable=True),
                dict(number=2, deck_b_ms=None, reliable=False, resumed=True)])

    def setUp(self):
        self.track = dict(cues=[1000,179000],bpm=120)
        self.info = dict(bpm=120,seconds=180,intro=12,outro=168,tail=180,
                         sound=0,breaks=[],**{"in":dict(phase=.02,quality=.8),
                                           "out":dict(phase=.02,quality=.8)})

    def test_edges(self):
        seq = [0]*5000
        for i in range(15,len(seq),50):
            seq[i:i+5] = [999]*5
        phase,quality = m.pulse(seq,120,0)
        self.assertGreater(quality,.9)
        self.assertAlmostEqual(phase,.15,delta=.035)
        self.assertEqual(m.pulse([0]*1000,120,0),(0,0))
        levels = [1]*500+[10]*1400+[2]*600+[12]*1000+[1]*400
        s = m.structure(levels)
        self.assertEqual((s["intro"],s["outro"],s["breaks"]),(5,35,[[19,25]]))

    def test_energy_labels_and_duplicate_manual_marks(self):
        def frame(*items):
            raw = b"\x01\x01"
            for ms,label in items:
                body = bytes(2)+ms.to_bytes(4,"big")+bytes(6)+label+b"\0"
                raw += b"CUE\0"+len(body).to_bytes(4,"big")+body
            return "GEOB",b"\0audio\0\0Serato Markers2\0\x01\x01"+base64.b64encode(raw),0
        frames = [frame((100,b"Energy 6"),(200,b" energy 10 "),(300,b"Energy 11"),
                        (400,b"Energy 5 manual"),(500,b""),(600,b"Energy 1")),
                  frame((100,b"Mix In"),(150000,b"Outro"),(190000,b"Energy 3"))]
        with patch("music_library.frames",return_value=frames):
            meta = dj_tags.read(Path(__file__),180000)
        self.assertEqual(meta["cues"],[100,200,300,400,500,600,150000])
        self.assertEqual(meta["energy_cues"],[200,600])
        self.assertEqual(meta["outro_ms"],150000)

    def test_energy_only_is_advisory_and_legacy_or_mixed_cues_win(self):
        soft = dict(self.track,energy_cues=self.track["cues"])
        pair = m.transition(soft,soft,self.info,self.info)
        self.assertFalse(pair["cue"])
        self.assertTrue(pair["energyCue"])
        self.assertAlmostEqual(pair["start"],1.02)
        mixed = dict(soft,cues=[1000,3000,177000,179000])
        pair = m.transition(mixed,mixed,self.info,self.info)
        self.assertTrue(pair["cue"])
        self.assertFalse(pair["energyCue"])
        self.assertAlmostEqual(pair["start"],3.02)
        self.assertAlmostEqual(pair["end"],177.02)
        for a,b in [(self.track,soft),(soft,self.track)]:
            self.assertTrue(m.transition(a,b,self.info,self.info)["cue"])

    def test_phase_and_tempo(self):
        for bpm in (120,121,122,123):
            p=m.transition(self.track,self.track,self.info,dict(self.info,bpm=bpm))
            self.assertIsNotNone(p)
            self.assertTrue(p["cue"])
            self.assertLessEqual(p["drift"],53)
            self.assertAlmostEqual(p["start"]+p["fade"]/2-.02,
                                   round((p["start"]+p["fade"]/2-.02)*bpm/60)*60/bpm,places=4)
            self.assertAlmostEqual((p["end"]-.02)*2,round((p["end"]-.02)*2))
        self.assertIsNone(m.transition(self.track,self.track,self.info,dict(self.info,bpm=128)))
        self.assertIsNone(m.transition(self.track,self.track,self.info,dict(self.info,breaks=[[2,7]])))
        self.assertIsNone(m.transition(self.track,self.track,self.info,None))

    def test_studio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            track = root/"clip.mp3"
            track.write_bytes(b"test"*40000)
            key=m.studio_grid.audio_key(track)
            (root/key[:2]).mkdir()
            entry=root/key[:2]/(key+".json")
            entry.write_text(json.dumps(dict(beat=dict(first=.02,bpm=120,conf=.9))))
            with patch.dict(os.environ,MUSICX_WAVE=tmp):
                self.assertEqual(m.verify_grid(track,self.track,self.info)["source"],"TagStudioSX")
                entry.write_text("invalid")
                self.assertIsNone(m.studio_grid.lookup(track))

    def test_carry(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,MUSICX_STATION="MusiCX Smart"):
            root=Path(tmp)
            queue=root/"rotation.m3u"
            queue.write_text("/music/1.mp3\n/music/2.mp3\n")
            pair=dict(next="/music/2.mp3",end=179,start=.5,fade=8,startFade=8)
            (root/"mix.json").write_text(json.dumps({"/music/1.mp3":pair}))
            self.assertIn('liq_cross_end_duration="8.00000"',choose(queue,root/"cursor"))
            (root/"mix.json").write_text("{}")
            next_uri=choose(queue,root/"cursor")
            self.assertIn('liq_cue_in="0.50000"',next_uri)
            self.assertIn('liq_cross_start_duration="8.00000"',next_uri)
            self.assertIn('liq_cross_end_duration="4.00000"',next_uri)
