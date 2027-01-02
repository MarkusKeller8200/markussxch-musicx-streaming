"""Synthetic checks for the first NAS rotation."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import nas_import as nas


class EarlyTests(unittest.TestCase):
    def test_resume_and_growth(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {str(root/f"{i}.mp3"): [i, 1000, 0, 0] for i in range(60)}
            cache = {f: [s, s[0] != 1] for f, s in list(files.items())[1:45]}
            with (patch.object(nas, "CACHE", root/"checks"),
                  patch.object(nas, "METER", root/"progress"),
                  patch.object(nas, "EARLY", root/"early"),
                  patch.object(nas, "valid", return_value=True) as check,
                  patch.object(nas, "stamp", side_effect=lambda p: files[str(p)]),
                  patch.object(nas, "publish", return_value={"revision": 1}) as send):
                selected = nas.inspect_files(files, cache, first=True)
                self.assertEqual(len(selected), 59)
                self.assertEqual(check.call_count, 16)
                send.assert_called_once()
                first = send.call_args.args[1]
                self.assertEqual(len(first), 20)
                self.assertNotIn(root/"1.mp3", first)
                self.assertNotIn(root/"0.mp3", first)
                self.assertEqual(nas.read(nas.EARLY)["n"], 20)
                nas.save(nas.EARLY, {"n":20, "at":0})
                nas.inspect_files(files, cache, first=True)
                self.assertEqual(len(send.call_args.args[1]), 40)
                nas.inspect_files(files, cache)
                self.assertEqual(send.call_count, 2)

    def test_no_premature_plan(self):
        with patch.object(nas, "publish") as send, patch.object(nas, "read", return_value={}):
            nas.interim(dict.fromkeys(range(40)), {}, list(range(19)), 0)
            send.assert_not_called()

    def test_interim_then_complete_auto_dj(self):
        import json
        import os

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for i in range(45):
                (root/f"{i:02}.mp3").write_bytes(str(i).encode())
            plans, stages = [], []

            def receive(method, url, body, role):
                if url.endswith("/plans/latest"):
                    plans.append(json.loads(body))

            def observe(phase, *args):
                stages.append(phase)

            # Advance the clock past the five-minute interval between batches.
            with (patch.object(nas, "MUSIC", root),
                  patch.object(nas, "CACHE", root/"checks"),
                  patch.object(nas, "STATE", root/"state"),
                  patch.object(nas, "EARLY", root/"early"),
                  patch.object(nas, "valid", return_value=True),
                  patch.object(nas, "show", side_effect=observe),
                  patch.object(nas, "time") as clock,
                  patch.dict(os.environ, MXT_AUTODJ="smart"),
                  patch.object(nas.radio, "request", side_effect=receive),
                  patch.object(nas.radio.transfer, "upload", return_value={"duration_ms":180000}),
                  patch.object(nas.radio.music_library, "read_track",
                               side_effect=lambda p, **kw: dict(id=p.stem, title=p.stem)),
                  patch.object(nas.radio.dj_tags, "read", return_value={"grid":None}),
                  patch.object(nas.radio.worker_analysis, "analyse", return_value=None),
                  patch.object(nas.radio.smartmix, "planned", return_value=None),
                  patch.object(nas.radio, "arrange", wraps=nas.radio.arrange) as arrange):
                clock.time.side_effect = range(1000, 10000, 301)
                clock.sleep.side_effect = [None, None, StopIteration]
                with self.assertRaises(StopIteration):
                    nas.watch()
                self.assertEqual([len({e["track_id"] for e in p["entries"]}) for p in plans],
                                 [20, 40, 45])
                arrange.assert_called_once()
                self.assertEqual(len(arrange.call_args.args[0]), 45)
                self.assertEqual(nas.read(nas.STATE)["imported"], 45)
                self.assertIn("1/2 · MP3-Prüfung", stages)
                self.assertIn("2/2 · Import und Analyse · Analyse", stages)
                self.assertEqual(stages[-1], "Abgeschlossen")
