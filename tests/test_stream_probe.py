import io
import random
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import stream_probe as probe


class ProbeTest(unittest.TestCase):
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
