import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, call, ANY
import musicx_launcher as app


class LauncherTest(unittest.TestCase):
    def test_probe_is_exclusive_across_launcher_profiles(self):
        other = app.HOME / "other"
        with app.service("stream_probe"), patch.object(app, "HOME", other):
            self.assertTrue(app.probe_running())
            with self.assertRaises(SystemExit), app.service("stream_probe"):
                self.fail("second probe started")
            with app.lock("live_check"):
                app.start_checks(True, self.launch)
                self.launch.assert_not_called()
            self.assertFalse(app.resume_probe())
        self.assertFalse(app.probe_running())

    def test_check_recovery_is_rate_limited_and_never_controls_sender(self):
        attempts=[]
        app.supervise_check(attempts)
        marker=app.HOME/"live_check.watch"
        marker.touch()
        with app.lock("live_check"):
            app.supervise_check(attempts)
        self.launch.assert_not_called()
        with patch.object(app.time,"monotonic",side_effect=[0,1,15,30,60,301]):
            for _ in range(6):
                app.supervise_check(attempts)
        self.assertEqual(self.launch.call_args_list,[call("live_check")]*4)
        self.run_command.assert_not_called()
        with app.lock("manual-live_check"):
            app.supervise_check([])
        self.assertFalse(marker.exists())
        marker.touch()
        (app.HOME/"live_check.stop").touch()
        app.supervise_check([])
        self.assertFalse(marker.exists())
        self.assertEqual(self.launch.call_count,4)

    def test_adaptive_reuses_live_sender(self):
        with patch.object(app,"adaptive_live",return_value=True), patch.object(app,"start") as start, \
                patch.object(app,"start_checks") as checks, patch.object(app,"launch_tab") as spawn:
            app.adaptive_tabs()
            start.assert_called_once_with(False,tabs=True,reuse=True)
            checks.assert_called_once_with(True,spawn)
            spawn.assert_not_called()

    def test_adaptive_releases_watchdog_lock_while_waiting(self):
        def wait(*args):
            self.assertFalse(app.running("launcher"))
        with patch.object(app,"adaptive_live",side_effect=[False,False,True]), patch.object(app,"start"), \
                patch.object(app,"start_checks") as checks, patch.object(app,"launch_tab") as spawn, \
                patch.object(app,"wait_for",side_effect=wait) as waiting:
            app.adaptive_tabs()
            spawn.assert_called_once_with("adaptive")
            waiting.assert_called_once()
            checks.assert_called_once()

    def test_resume_only_incomplete_same_source_once(self):
        with patch("stream_probe.latest_series",return_value=("old",6,None,"start")) as latest, \
             patch("dashboard.live_info",return_value={"stream_start_iso8601":"other"}) as info, \
             patch.object(app,"launch_tab") as launch:
            self.assertFalse(app.resume_probe())
            info.return_value={"stream_start_iso8601":"start"}
            with app.lock("manual-stream_probe"):
                self.assertFalse(app.resume_probe())
            with app.lock("stream_probe"):
                self.assertFalse(app.resume_probe())
            latest.return_value=("old",6,6,"start")
            self.assertFalse(app.resume_probe())
            launch.assert_not_called()
            latest.return_value=("old",6,10,"start")
            with patch.object(app,"probe_running",side_effect=[False,True]):
                self.assertTrue(app.resume_probe())
            launch.assert_called_once_with("stream_probe",resume=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(app, "HOME", Path(tmp.name)))
        self.enterContext(patch("rolling.STATE", Path(tmp.name)/"data"/"rolling.json"))
        self.run_command = self.enterContext(patch.object(app.subprocess, "run"))
        self.ids = self.enterContext(patch.object(app, "containers", return_value=[]))
        self.enterContext(patch.object(app, "smart", return_value=True))
        self.occupied = self.enterContext(patch.object(app, "occupied", return_value=False))
        self.launch = self.enterContext(patch.object(app, "launch"))
        self.guard = self.enterContext(patch.object(app, "ensure_watchdog"))

    def test_repair_check_replaces_only_timestamp_writer(self):
        import rolling
        rolling.STATE.parent.mkdir()
        log = rolling.STATE.with_name("live-check-100.jsonl")
        stop = app.HOME/"live_check.stop"
        def active(name):
            return name == "live_check" and not stop.exists()
        with patch.object(app, "running", side_effect=active), patch.object(app,"launch_tab") as launch, \
             patch("live_check.sample", return_value={"source":"start"}) as sample, \
             patch("live_check.latest", return_value={"state":"stale"}) as latest, \
             patch.object(app.time,"time",return_value=180):
            log.write_text('{"time":100}\n{"time":160,"source":"start","ms":123}\n')
            with self.assertRaises(RuntimeError):
                app.repair_check()
            log.write_text('{"time":100}\n{"time":160}\n')
            sample.return_value={}
            with self.assertRaises(RuntimeError):
                app.repair_check()
            self.assertFalse(stop.exists())
            sample.return_value={"source":"start"}
            latest.side_effect=[{"state":"stale"},{"state":"running"}]
            app.repair_check()
            self.assertTrue(stop.exists())
            launch.assert_called_once_with("live_check")

    def test_repair_check_retracts_stop_on_timeout(self):
        with patch.object(app,"running",side_effect=lambda name: name=="live_check"), \
             patch("live_check.latest", return_value={"state":"missing","last":{"time":1}}), \
             patch("live_check.sample",return_value={"source":"start"}), \
             patch.object(app,"legacy_check_active",return_value=True), \
             patch.object(app,"wait_for",side_effect=RuntimeError("timeout")), \
             patch.object(app,"launch_tab") as launch:
            with self.assertRaisesRegex(RuntimeError,"timeout"):
                app.repair_check()
            launch.assert_not_called()
            self.assertFalse((app.HOME/"live_check.stop").exists())

    def test_repair_check_preserves_manual_and_active_series(self):
        with patch.object(app,"launch_tab") as launch, patch("live_check.latest",return_value={"state":"running"}):
            with app.lock("manual-live_check"), self.assertRaises(RuntimeError):
                app.repair_check()
            app.repair_check()
            launch.assert_not_called()
            self.assertFalse((app.HOME/"live_check.stop").exists())

    def test_failed_check_starts_only_new_measurement(self):
        import live_check
        previous = dict(state="failed", file="live-check-100.jsonl")
        current = dict(state="running", file="live-check-200.jsonl", last=dict(ms=live_check.TARGET))
        with patch("live_check.latest", side_effect=[previous,current]), \
                patch("live_check.sample", return_value=dict(source="live", ms=live_check.TARGET)), \
                patch.object(app, "launch_tab") as launch:
            app.repair_check()
            launch.assert_called_once_with("live_check")
            self.assertFalse((app.HOME/"live_check.stop").exists())
            self.run_command.assert_not_called()

    def test_failed_check_preserves_existing_work(self):
        import live_check
        with patch("live_check.latest", return_value=dict(state="failed")), \
                patch("live_check.sample") as sample, patch.object(app,"launch_tab") as launch:
            for value in ({}, dict(ms=live_check.TARGET-1), dict(ms=live_check.TARGET,fallback=True)):
                sample.return_value = value
                with self.assertRaises(RuntimeError):
                    app.repair_check()
            sample.return_value = dict(source="live", ms=live_check.TARGET)
            with app.lock("live_check"), self.assertRaises(RuntimeError):
                app.repair_check()
            (app.HOME/"live_check.watch").touch()
            with self.assertRaises(RuntimeError):
                app.repair_check()
            launch.assert_not_called()
            self.assertTrue((app.HOME/"live_check.watch").exists())

    def test_passed_run_is_preserved(self):
        with patch("live_check.latest", return_value=dict(state="passed")), \
                patch.object(app,"launch_tab") as launch:
            app.repair_check()
            launch.assert_not_called()

    def test_restart_only_dashboard(self):
        def active(name):
            return name == "dashboard" and not (app.HOME / "dashboard.stop").exists()
        with patch.object(app, "running", side_effect=active), patch.object(app, "launch_tab") as launch, \
                patch.object(app, "ready", return_value=False), patch.object(app.os, "startfile", create=True):
            app.restart_dashboard()
        launch.assert_called_once_with("dashboard")
        self.assertEqual(list(app.HOME.glob("*.stop")), [app.HOME / "dashboard.stop"])
        self.run_command.assert_not_called()

    def test_manual_dashboard_untouched(self):
        with app.lock("manual-dashboard"), self.assertRaises(RuntimeError):
            app.restart_dashboard()
        self.assertFalse((app.HOME / "dashboard.stop").exists())

    def test_restart_queue(self):
        (app.HOME / "dashboard.watch").touch()
        with app.lock("dashboard"):
            self.assertFalse(app.request_restart("dashboard"))
            with app.lock("watchdog"):
                self.assertFalse(app.request_restart("pilot"))
                self.assertFalse(app.request_restart("player"))
                self.assertTrue(app.request_restart("dashboard"))
                self.assertFalse(app.request_restart("dashboard"))
                self.assertEqual(app.service_status()["dashboard"], "pending")

    def test_restart_files_are_fixed(self):
        with app.lock("watchdog"), app.lock("player"):
            (app.HOME / "player.watch").touch()
            for unknown in ("", "pilot", "watchdog", "other/player"):
                self.assertFalse(app.request_restart(unknown))
            self.assertTrue(app.request_restart("player"))
            self.assertFalse(app.request_restart("player"))
            self.assertEqual(list(app.HOME.glob("*.restart")), [app.HOME / "player.restart"])

    def test_retry_limit_and_fallback(self):
        attempts = []
        self.launch.side_effect = RuntimeError("offline")
        with patch.object(app, "launch_tab", side_effect=OSError("terminal")) as tab, \
                patch.object(app.time, "monotonic", side_effect=[0, 1, 6, 17, 35]):
            for _ in range(5):
                app.supervise("dashboard", attempts)
        tab.assert_called_once_with("dashboard")
        self.assertEqual(self.launch.call_args_list, [call("dashboard"), call("dashboard")])
        self.assertTrue((app.HOME / "dashboard.failed").exists())

    def test_watchdog_respects_stop_manual_and_ports(self):
        with patch.object(app, "launch_tab") as tab:
            with app.lock("manual-player"):
                app.supervise("player", [])
            self.occupied.return_value = True
            app.supervise("dashboard", [])
            self.occupied.return_value = False
            (app.HOME / "watchdog.stop").touch()
            app.supervise("player", [])
            tab.assert_not_called()
            self.launch.assert_not_called()

    def test_watchdog_restarts_requested_service_only(self):
        started = []
        def active(name):
            return name == "player" and (started or not (app.HOME / "player.stop").exists())
        (app.HOME / "player.restart").touch()
        with patch.object(app, "running", side_effect=active), patch.object(app, "ready", return_value=True), \
                patch.object(app, "launch_tab", side_effect=started.append):
            app.supervise("player", [])
        self.assertEqual(started, ["player"])
        self.assertFalse((app.HOME / "player.restart").exists())
        self.assertEqual(list(app.HOME.glob("*.stop")), [app.HOME / "player.stop"])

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

    def test_existing_servers_get_only_status_tabs(self):
        with patch.object(app, "ready", return_value=True), \
             patch.object(app, "open_tab") as spawn, patch.object(app, "wait_for"):
            for name in app.PORTS:
                app.launch_tab(name)
                with app.lock("tab-" + name):
                    app.launch_tab(name)
            self.assertEqual(spawn.call_args_list, [call(n, status=True) for n in app.PORTS])
        self.run_command.assert_not_called()

    def test_repeat_from_three_tabs_then_five(self):
        with patch.object(app.sys, "argv", ["musicx_launcher.py", "tabs"]), \
             patch.object(app, "ready", return_value=True), \
             patch.object(app, "open_tab") as spawn, \
             patch.object(app.os, "startfile", create=True) as browser, \
             patch("live_check.sample", side_effect=AssertionError("already measuring")), \
             app.lock("live_check"), app.lock("stream_probe"):
            with patch.object(app, "wait_for"):
                app.main()
            self.assertEqual(spawn.call_args_list, [call(n, status=True) for n in app.PORTS])
            spawn.reset_mock()
            with app.lock("tab-dashboard"), app.lock("tab-player"):
                app.main()
            spawn.assert_not_called()
            self.assertEqual(browser.call_count, 2)
            self.ids.assert_not_called()
            self.run_command.assert_not_called()

    def test_only_missing_probe_is_started(self):
        with patch.object(app.sys, "argv", ["musicx_launcher.py", "tabs"]), \
             patch.object(app, "ready", return_value=True), \
             patch.object(app.os, "startfile", create=True), \
             patch.object(app, "open_tab") as spawn, patch.object(app, "wait_for"), \
             app.lock("manual-live_check"), app.lock("tab-dashboard"), app.lock("tab-player"):
            app.main()
            spawn.assert_called_once_with("stream_probe")

    def test_cold_start_hands_off_once(self):
        with patch.object(app.sys, "argv", ["musicx_launcher.py", "tabs"]), \
             patch.object(app, "smart", return_value=False), patch.object(app, "open_tab") as spawn:
            app.main()
            spawn.assert_called_once_with("pilot")
            self.assertFalse(app.running("launcher"))

    def test_status_without_launching_any_service(self):
        with patch.object(app.sys, "argv", ["musicx_launcher.py", "status"]), \
             patch.object(app, "attach") as attach:
            app.main()
            self.assertEqual(attach.call_args_list, [call("dashboard"), call("player")])
        self.run_command.assert_not_called()
        self.launch.assert_not_called()

    def test_status_stops_without_stopping_server(self):
        with app.lock("manual-player"), patch.object(app, "ready", return_value=True), \
             patch.object(app.time, "sleep", side_effect=lambda _: (app.HOME / "tab-player.stop").touch()):
            app.watch("player")
            self.assertTrue(app.running("manual-player"))
            self.assertFalse(app.running("tab-player"))
            self.assertFalse((app.HOME / "player.stop").exists())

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
