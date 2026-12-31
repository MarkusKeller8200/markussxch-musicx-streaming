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
