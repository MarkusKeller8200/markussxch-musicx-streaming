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

    def test_terminal_and_fallback(self):
        with patch.object(app.shutil, "which", return_value="wt.exe"), \
             patch.object(app.subprocess, "Popen") as spawn, \
             patch.object(app.subprocess, "CREATE_NEW_CONSOLE", 16, create=True):
            spawn.return_value.wait.return_value = 0
            for name in app.TITLES:
                app.open_tab(name)
                args = spawn.call_args.args[0]
                self.assertEqual(args[:4], ["wt.exe", "-w", "MusiCX", "new-tab"])
                self.assertEqual(args[-4:], ["/d", "/c", "MusiCX-Tab.cmd", name])
                self.assertIn(str(app.ROOT), args)
            spawn.return_value.wait.return_value = 1
            app.open_tab("player")
            self.assertEqual(spawn.call_args.kwargs["creationflags"], 16)

    def test_tabs_and_browser_order(self):
        events = []
        self.ids.return_value = ["active"]
        with patch.object(app, "launch_tab", side_effect=events.append), \
             patch.object(app.os, "startfile", side_effect=events.append, create=True), \
             patch("live_check.sample", return_value=True):
            app.start(True, tabs=True)
        self.assertEqual(events, ["dashboard", "player", app.DASHBOARD, "live_check", "stream_probe"])
        self.run_command.assert_not_called()

    def test_manual_and_managed_checks(self):
        for managed in (False, True):
            name = "stream_probe"
            (app.HOME / "stream_probe.stop").unlink(missing_ok=True)
            with patch.dict(app.os.environ, MUSICX_TAB=name if managed else ""), \
                 app.service(name) as stopped, patch.object(app, "open_tab") as spawn:
                app.launch_tab(name)
                spawn.assert_not_called()
                self.assertFalse(stopped())
                (app.HOME / "stream_probe.stop").touch()
                self.assertEqual(stopped(), managed)
