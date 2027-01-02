"""Exercise the external listener's silence alarm with disposable MP3s."""
import json
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import patch

import signal_watch as watch


class AlarmTest(unittest.TestCase):
    def test_silence_log_and_recovery(self):
        if not watch.decoder():
            self.skipTest("FFmpeg required")

        def mp3(source):
            return subprocess.check_output([
                watch.decoder(), "-nostdin", "-v", "error", "-f", "lavfi", "-i", source,
                "-t", "2", "-b:a", "192k", "-f", "mp3", "pipe:1"], timeout=10)

        muted = watch.decode(mp3("anullsrc=r=44100:cl=stereo"))
        tone = watch.decode(mp3("sine=frequency=440"))
        observer = watch.Observer()
        with tempfile.TemporaryDirectory() as tmp, patch.object(watch, "STATE", Path(tmp)/"signal.json"):
            elapsed = 0
            for _ in range(6):
                elapsed += muted[0]
                status = observer.observe(elapsed, True, muted)
                self.assertEqual(status, "silent" if elapsed >= watch.LIMIT else "quiet")
                watch.publish(status)
            self.assertEqual(json.loads(watch.STATE.read_bytes())["status"], "silent")
            watch.publish(observer.observe(elapsed + tone[0], True, tone))
            self.assertEqual(json.loads(watch.STATE.read_bytes())["status"], "sound")
