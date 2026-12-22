import io
import random
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import stream_probe as probe


class ProbeTest(unittest.TestCase):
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
            pair = dict(next="/music/b.mp3")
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
