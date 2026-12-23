import io
import json
import random
import unittest
from unittest.mock import patch

from teststream_clock import RATE, compare, expected, probe


class ListenerTiming(unittest.TestCase):
    def setUp(self):
        self.clock = dict(start=10, windows=[
            dict(zero=24, tracks=[{"id": "a"}], plan=dict(end=120, fade=8, returnSeconds=12)),
            dict(zero=140, tracks=[{"id": "b"}], plan=dict(end=124, fade=4))])

    def test_prefetch_does_not_switch_titles(self):
        self.assertEqual(expected(self.clock), ({"id": "a"}, 98))
        self.clock["start"] = 46
        self.assertEqual(expected(self.clock), ({"id": "b"}, 26))

    def test_skip_transition_and_tempo_return(self):
        for t in (None, 19, 24, 31, 34, 44, 160):
            self.clock["start"] = t
            with self.subTest(t=t), self.assertRaises(ValueError):
                expected(self.clock)

    def test_positive_and_negative_offsets(self):
        rng = random.Random(135)
        ref = rng.choices([-200, 200], k=8*RATE)
        for shift in (-60, 0, 40):
            audio = ref[RATE+shift:7*RATE+shift]
            self.assertEqual(compare(audio, ref, 1)["audio_minus_clock_ms"], shift/2)
        with self.assertRaisesRegex(ValueError, "widersprechen"):
            compare(ref[RATE:4*RATE]+ref[4*RATE+30:], ref, 1)

    def test_reject_silence_and_repeats(self):
        for ref in ([0]*(8*RATE), [-200, 200]*(4*RATE)):
            with self.assertRaisesRegex(ValueError, "eindeutig"):
                compare(ref, ref, 1)

    @patch("teststream_clock.urllib.request.build_opener")
    def test_same_listener_key_and_short_read(self, opener):
        stream = io.BytesIO(b"partial")
        response = io.BytesIO(json.dumps({"listenerClock": self.clock}).encode())
        client = opener.return_value
        client.open.side_effect = [stream, response]
        with self.assertRaisesRegex(ValueError, "unterbrochen"):
            probe()
        audio, status = [call.args[0] for call in client.open.call_args_list]
        self.assertIn("/musicx-test.mp3?listen=", audio)
        self.assertEqual(status, audio.replace("/musicx-test.mp3", "/api/status"))
        self.assertTrue(stream.closed and response.closed)
