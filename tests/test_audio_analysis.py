import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import audio_analysis as audio
import smartmix


def accents(strong):
    bass = [0]*12000
    for n in range(240):
        bass[10+50*n] = 200 if strong(n) else 100
    return audio.analyse_signal(bass,[400]*len(bass),120)


class AnalysisTest(unittest.TestCase):
    level = [0]*500+[400]*5000+[0]*500

    def test_decoder_diagnostics_are_public_categories_not_paths(self):
        for code,stderr,frames,status,issues in (
            (0,b"private/path: Header missing",6000,"warning",["header"]),
            (0,b"packet error",6000,"warning",["decoder"]),
            (0,b"",5600,"warning",["duration"]),
            (1,b"Invalid data found when processing input",0,"unreadable",["decoder","unreadable"]),
            (0,b"",6000,"warning",["silent"]),
        ):
            pcm = bytes(160*frames) if "silent" in issues else b"\x01\x00"*80*frames
            proc = subprocess.CompletedProcess([],code,pcm,stderr)
            with self.subTest(issues=issues), patch("stream_probe.decoder",return_value="ffmpeg"), \
                    patch.object(smartmix.subprocess,"run",return_value=proc) as run:
                result = audio.analyse(Path("test.mp3"),120,60000)
                run.assert_called_once()
                self.assertEqual(result["audioCheck"]["status"],status)
                self.assertEqual(result["audioCheck"]["issues"],issues)
                self.assertEqual(result["audioCheck"]["deltaMs"],frames*10-60000)
                self.assertNotIn("private",str(result))
                self.assertNotIn("grid",result)

    def test_cover_errors_are_separate_from_audio_errors(self):
        for extra,expected in [(b"",[]),(b"[mp3float @ 123] Header missing",["header"])]:
            proc = subprocess.CompletedProcess([],0,b"\x01\x00"*80*500,b"[png @ 123] chunk too big\n"+extra)
            with patch("stream_probe.decoder",return_value="ffmpeg"), \
                    patch.object(smartmix.subprocess,"run",return_value=proc):
                check = audio.analyse(Path("test.mp3"),120,5000)["audioCheck"]
                self.assertTrue(check["coverWarning"])
                self.assertEqual(check["issues"],expected)
                self.assertEqual(check["status"],"warning" if extra else "ok")

    def test_decoder_setup_failure_is_not_a_bad_track(self):
        proc = subprocess.CompletedProcess([],1,b"",b"filter not found")
        with patch("stream_probe.decoder",return_value="ffmpeg"), \
                patch.object(smartmix.subprocess,"run",return_value=proc), \
                self.assertRaises(subprocess.CalledProcessError):
            audio.analyse(Path("test.mp3"),120,60000)

    def test_short_clip_gets_a_decoder_check_without_grid(self):
        with patch("stream_probe.decoder",return_value="ffmpeg"), \
                patch.object(smartmix,"envelope",return_value=([0]*500,[1]*500)):
            result = audio.analyse(Path("jingle.mp3"),None,5000)
            self.assertEqual(result["audioCheck"]["status"],"ok")
            self.assertNotIn("grid",result)
            with self.assertRaises(ValueError):
                audio.analyse(Path("long.mp3"),120,1800001)

    def test_ambiguous_or_contradictory_accents(self):
        for strong in (lambda n: True,lambda n:n%2==0,lambda n:n%4==(0 if n<120 else 2)):
            self.assertIsNone(accents(strong)["downbeat"])

    def test_phrase_length_and_pickup(self):
        for bars in (8,16,32):
            beats = 4*bars
            bass = [0]*(beats*8*50)
            for n in range(beats*8):
                bass[50*n+4] = 100
            level = [100 if (i-5)//beats%2 else 400 for i in range(beats*8) for _ in range(50)]
            a = audio.analyse_signal(bass,level,120)
            self.assertEqual(a["phrase"],dict(first=2.5,last=2.5,bars=bars))
        self.assertIsNone(audio.phrase_grid([[0,32,64],[100,132,164]],.5,0,0))
        self.assertIsNone(audio.phrase_grid([[0,32,64],[96,132,192]],.5,0,0))
        noisy = [[32,143,156,175,212,276,340],[372,404,468,532,596]]
        self.assertEqual(audio.phrase_grid(noisy,.5,0,0)["bars"],16)
        self.assertIsNone(audio.phrase_grid([[0,4,32,36,64,68],[96,128,160]],.5,0,0))

    def test_phrase_planning_safe_window(self):
        t = dict(ms=120000,bpm=120,cues=[],outro_ms=100000)
        x = smartmix.library_info(t,accents(lambda n:n%4==0))
        y = dict(x,phrase=dict(bars=16,first=2.06))
        x["phrase"] = dict(bars=8,last=.06)
        pair = smartmix.planned(t,t,x,y)
        self.assertEqual(pair["phraseBars"],[8,16])
        self.assertAlmostEqual(pair["end"]-pair["fade"],96.06)
        self.assertAlmostEqual(pair["start"],2.06)
        for unsafe in (dict(x,breaks=[[96,97]]),dict(x,phrase=dict(bars=8,last=10.06))):
            self.assertIsNone(smartmix.planned(t,t,unsafe,y)["phraseBars"])
        self.assertIsNone(smartmix.planned(t,dict(t,cues=[0]),x,y)["phraseBars"])

    def test_section_changes_and_conflicting_bass(self):
        for k in range(4):
            level = [100 if (i-k)//32%2 else 400 for i in range(512) for _ in range(50)]
            bass = [0]*len(level)
            for i in range(512):
                bass[50*i+4] = 100
            a = audio.analyse_signal(bass,level,120)
            self.assertEqual(a["downbeat"]["method"],"sections")
            self.assertAlmostEqual(a["downbeat"]["first"],k*.5)
            for i in range((k+2)%4,512,4):
                bass[50*i+4] = 200
            self.assertIsNone(audio.analyse_signal(bass,level,120)["downbeat"])

    def test_all_four_positions_and_phase_wrap(self):
        for k in range(4):
            a = accents(lambda n:n%4==k)
            self.assertFalse(a["downbeat"]["confirmed"])
            self.assertAlmostEqual(a["downbeat"]["first"],a["grid"]["first"]+k*.5)
        b = [0]*12000
        for n in range(239):
            b[50*n+(3 if n<120 else 5)] = 200 if n%4==0 else 100
        a = audio.analyse_signal(b,[400]*len(b),120)
        self.assertAlmostEqual((a["downbeat"]["last"]-a["downbeat"]["first"])%2,.02)

    def test_planner_uses_matching_cache_and_respects_outro(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"track.mp3"
            path.write_bytes(b"test")
            db = Path(tmp)/"cache.db"
            t = dict(id="a",size=4,stamp=path.stat().st_mtime_ns,bpm=120,ms=120000,
                     cues=[],outro_ms=100000)
            with patch.object(audio,"analyse",return_value=accents(lambda n:n%4==2)):
                audio.cached(db,t,path)
            cache = {}
            smartmix.apply_library([t],{"a":t["stamp"]+1},cache,db)
            self.assertFalse(cache)
            with patch.object(smartmix,"envelope",side_effect=AssertionError):
                smartmix.apply_library([t],{"a":t["stamp"]},cache,db)
            x = cache["a"]
            y = smartmix.library_info(t,accents(lambda n:n%4==1))
            p = smartmix.planned(t,t,x,y)
            self.assertTrue(p["barEstimated"])
            self.assertAlmostEqual(p["start"],.56)
            self.assertAlmostEqual(p["end"]-p["fade"],99.06)
            self.assertIsNone(smartmix.library_info(dict(t,grid={"first":.1}),accents(lambda n:True)))
            self.assertIsNone(smartmix.library_info(dict(t,bpm=125),accents(lambda n:True)))
            self.assertFalse(smartmix.planned(t,t,x,dict(y,downbeat=None))["barEstimated"])
            self.assertFalse(smartmix.planned(t,t,dict(x,breaks=[[99,99.5]]),y)["barEstimated"])

    def clicks(self, shift=0):
        bass = [0]*6000
        for i in range(510,5500,50):
            bass[i+(shift if i>=3000 else 0)] = 100
        return bass

    def test_missing_tempo(self):
        a = audio.analyse_signal(self.clicks(),self.level,None)
        self.assertEqual(a["tempoSource"],"audio")
        self.assertAlmostEqual(a["bpm"],120)
        self.assertTrue(a["grid"]["stable"])
        self.assertIsNone(a["downbeat"])
        self.assertTrue(4.5 <= a["intro"] <= 5)
        self.assertTrue(54.5 <= a["outro"] <= 55)

    def test_phase_shift(self):
        a = audio.analyse_signal(self.clicks(10),self.level,120)
        self.assertEqual(a["tempoSource"],"id3")
        self.assertFalse(a["grid"]["stable"])
        self.assertAlmostEqual(a["grid"]["driftMs"],100,delta=10)

    def test_weak_or_silent(self):
        with self.assertRaises(ValueError):
            audio.analyse_signal([0]*6000,[0]*6000,120)
        for bpm in (None,120):
            a = audio.analyse_signal([0]*6000,self.level,bpm)
            self.assertIsNone(a["grid"])
            self.assertEqual(a["bpm"],bpm)

    def test_file_change(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(audio,"analyse") as run:
            path = Path(tmp)/"a.mp3"
            cache = Path(tmp)/"cache.db"
            path.write_bytes(b"test")
            t = dict(size=4,stamp=path.stat().st_mtime_ns,id="a",ms=60000,bpm=120)
            run.return_value={"intro":5}
            audio.cached(cache,t,path)
            run.return_value={"intro":5,"audioCheck":{"status":"ok"}}
            run.reset_mock()
            for _ in range(2):
                self.assertEqual(audio.cached(cache,t,path),run.return_value)
            self.assertEqual(run.call_count,1)
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                audio.cached(cache,t,path)
            t.update(size=7,stamp=path.stat().st_mtime_ns)
            audio.cached(cache,t,path)
            self.assertEqual(run.call_count,2)
