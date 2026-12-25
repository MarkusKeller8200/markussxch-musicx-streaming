import shutil
import subprocess
import unittest

import signal_watch as watch


class SignalTest(unittest.TestCase):
    def test_pause_and_outage_are_independent(self):
        check = watch.Observer().observe
        self.assertEqual(check(0, True, (8, True)), "quiet")
        self.assertEqual(check(8, True, (1, False)), "sound")
        self.assertEqual(check(9, True, (2, True)), "quiet")
        self.assertEqual(check(17, True, (8, True)), "silent")
        self.assertEqual(check(18, False), "reconnecting")
        self.assertEqual(check(28, False), "offline")
        self.assertEqual(check(29, True), "checking")
        self.assertEqual(check(39, True), "undecodable")
        self.assertEqual(check(40, True, (2, False)), "sound")

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg unavailable")
    def test_decode_generated_silence_and_tone(self):
        try:
            subprocess.run(["ffmpeg", "-version"], check=True, stdout=subprocess.DEVNULL, timeout=5)
        except OSError:
            self.skipTest("FFmpeg cannot be started")
        for source, expected in [("anullsrc", True), ("sine=frequency=440", False)]:
            chunk = subprocess.check_output([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, "-t", "3",
                "-b:a", "192k", "-f", "mp3", "pipe:1"], timeout=10)
            seconds, silent = watch.decode(chunk[1500:1500+watch.WINDOW])
            self.assertGreater(seconds, 1.8)
            self.assertEqual(silent, expected)
