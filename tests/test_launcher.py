import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, call, ANY
import musicx_launcher as app


class LauncherTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(app, "HOME", Path(tmp.name)))
        self.run_command = self.enterContext(patch.object(app.subprocess, "run"))
        self.ids = self.enterContext(patch.object(app, "containers", return_value=[]))
        self.enterContext(patch.object(app, "smart", return_value=True))
        self.occupied = self.enterContext(patch.object(app, "occupied", return_value=False))
        self.launch = self.enterContext(patch.object(app, "launch"))

    def test_new_station_and_stop(self):
        self.ids.side_effect = [[], [], ["a", "b"], ["a", "b"]]
        app.start(False)
        self.assertEqual(self.launch.call_args_list, [call("dashboard"), call("player")])
        app.stop()
        self.assertEqual(self.run_command.call_args_list, [
            call([ANY, "pilot.py", action], cwd=app.ROOT, check=True)
            for action in ("smart", "down")])

    def test_existing_station_untouched(self):
        self.ids.return_value = ["external"]
        app.start(False)
        app.stop()
        self.run_command.assert_not_called()

    def test_replaced_station_untouched(self):
        (app.HOME / "containers").write_text("old", encoding="ascii")
        self.ids.return_value = ["new"]
        app.stop()
        self.run_command.assert_not_called()

    def test_busy_port(self):
        self.occupied.return_value = True
        with patch.object(app, "ready", return_value=False), self.assertRaises(RuntimeError):
            app.start(False)
        self.run_command.assert_not_called()
        self.launch.assert_not_called()

    def test_lock_released(self):
        with app.lock("launcher"):
            self.assertTrue(app.running("launcher"))
        self.assertFalse(app.running("launcher"))
