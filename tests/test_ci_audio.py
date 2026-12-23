import subprocess
import unittest
from unittest.mock import patch

import ci_audio as ci


class AudioPlan(unittest.TestCase):
    def test_scope(self):
        ui = ["dashboard/index.html", "dashboard/monitor.js", "dashboard/ui.css", "README.md"]
        self.assertFalse(ci.needs_audio(ui))
        for path in ("pilot.py", "compose.yaml", "pilot/radio.liq", "dashboard/ui.js",
                     "VERSION", "new.py", ".github/blueprint.toml", "tests/test_pilot.py"):
            self.assertTrue(ci.needs_audio(ui + [path]))
        self.assertTrue(ci.needs_audio([]))
        self.assertTrue(ci.needs_audio(None))

    @patch("ci_audio.subprocess.check_output")
    def test_diff(self, run):
        a, b = "a"*40, "b"*40
        run.return_value = b"pilot.py\0dashboard/monitor.js\0"
        pr = {"base":{"sha":a}, "head":{"sha":b, "ref":"feature/ui"}}
        self.assertTrue(ci.needs_audio(ci.changed_paths("pull_request", {"pull_request":pr})))
        self.assertIn(a + "..." + b, run.call_args.args[0])
        self.assertIn("--no-renames", run.call_args.args[0])
        ci.changed_paths("push", {"before":a, "after":b})
        self.assertIn(a + ".." + b, run.call_args.args[0])
        pr["head"]["ref"] = "release/0.2.0"
        self.assertIsNone(ci.changed_paths("pull_request", {"pull_request":pr}))
        self.assertIsNone(ci.changed_paths("push", {"before":"0"*40, "after":b}))
        self.assertIsNone(ci.changed_paths("workflow_dispatch", {}))

    @patch("ci_audio.subprocess.call", return_value=7)
    @patch("ci_audio.Path.read_text", return_value="{}")
    @patch.dict("ci_audio.os.environ", GITHUB_EVENT_PATH="event.json", GITHUB_EVENT_NAME="push")
    def test_fallback_and_exit_code(self, read, launch):
        with patch.object(ci, "changed_paths", return_value=["dashboard/ui.css"]):
            self.assertEqual(ci.main(), 0)
            launch.assert_not_called()
        with patch.object(ci, "changed_paths", side_effect=subprocess.CalledProcessError(1, "git")):
            self.assertEqual(ci.main(), 7)
            launch.assert_called_once_with([ci.sys.executable, "pilot.py", "test"])
