"""Local Windows pilot lifecycle. Only the launcher controls managed services."""
import argparse
from contextlib import contextmanager, nullcontext
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
from urllib.request import build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parent
HOME = Path(os.getenv("LOCALAPPDATA", Path.home())) / "MusiCX" / "pilot"
PORTS = {"dashboard": 18081, "player": 18082}
SERVICES = (*PORTS, "live_check", "stream_probe")
TITLES = {"pilot": "01 Sender", "dashboard": "02 Dashboard", "player": "03 Player", "adaptive": "06 Adaptive Engine",
          "live_check": "04 Dauertest 48h", "stream_probe": "05 Beatmatching x10"}
DASHBOARD = "http://127.0.0.1:18081/#dashboard"


@contextmanager
def lock(name, directory=None):
    # Released by the OS even after a crash or reboot.
    directory = HOME if directory is None else directory
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / (name + ".lock")).open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
        else:
            yield True


def running(name):
    with lock(name) as acquired:
        return not acquired


def open_tab(name, status=False, resume=False):
    # Pass only fixed identifiers to cmd. Paths with spaces stay separate arguments.
    cmd = [os.environ.get("ComSpec", "cmd.exe"), "/d", "/c", "MusiCX-Tab.cmd", name]
    if status:
        cmd.append("status")
    elif resume and name == "stream_probe":
        cmd.append("resume")
    wt = shutil.which("wt.exe")
    if wt:
        try:
            proc = subprocess.Popen([wt, "-w", "MusiCX", "new-tab", "--title", TITLES[name],
                                     "--suppressApplicationTitle", "-d", str(ROOT), *cmd], cwd=ROOT)
            try:
                if proc.wait(timeout=2) == 0:
                    return
            except subprocess.TimeoutExpired:
                return  # The first terminal can remain open for its entire lifetime.
        except OSError:
            pass
    subprocess.Popen(cmd, cwd=ROOT, creationflags=subprocess.CREATE_NEW_CONSOLE)


@contextmanager
def service(name):
    # Manual sessions are detected separately and never stopped by Stop-MusiCX.
    managed = os.environ.get("MUSICX_TAB") == name
    shared = probe_lock() if name == "stream_probe" else nullcontext(True)
    with shared as sole, lock(name if managed else "manual-" + name) as acquired:
        if not sole or not acquired or running("manual-" + name if managed else name):
            raise SystemExit(f"{name} laeuft bereits.")
        stop = HOME / (name + ".stop")
        yield stop.exists if managed else lambda: False


def serve(server, name):
    visible = os.environ.get("MUSICX_TAB") == name
    tab = lock("tab-" + name) if visible else nullcontext()
    with service(name) as stopped, tab:
        server.timeout = .5
        try:
            while not stopped():
                server.handle_request()
        except KeyboardInterrupt:
            pass


def watch(name):
    url = DASHBOARD if name == "dashboard" else f"http://127.0.0.1:{PORTS[name]}/"
    print(url, flush=True)
    print("Statusanzeige. Der Dienst laeuft separat. Strg+C schliesst nur diese Anzeige.")
    with lock("tab-" + name) as acquired:
        if not acquired:
            return
        stop = HOME / ("tab-" + name + ".stop")
        previous = None
        try:
            while not stop.exists():
                online = ready(name)
                if online != previous:
                    print(time.strftime("%H:%M:%S"), "Erreichbar" if online else "Nicht erreichbar", flush=True)
                    previous = online
                for _ in range(15):
                    if stop.exists():
                        return
                    time.sleep(1)
        except KeyboardInterrupt:
            pass


def attach(name):
    key = "tab-" + name
    if running(key):
        print(TITLES[name], "bereits sichtbar.")
        return
    (HOME / (key + ".stop")).unlink(missing_ok=True)
    open_tab(name, status=True)
    wait_for(lambda: running(key), 15, f"Status-Tab {name} nicht bereit.")


def launch_tab(name, resume=False):
    if name in PORTS and ready(name):
        print(name, "laeuft bereits.")
        attach(name)
        return
    if running(name) or running("manual-" + name):
        print(name, "bereits gestartet.")
        return
    if name in PORTS and running("tab-" + name):
        # Replace a disconnected observer with the actual server tab.
        (HOME / ("tab-" + name + ".stop")).touch()
        wait_for(lambda: not running("tab-" + name), 6, f"Status-Tab {name} noch aktiv.")
    (HOME / (name + ".stop")).unlink(missing_ok=True)
    print("Oeffne", TITLES[name], flush=True)
    if resume:
        open_tab(name, resume=True)
    else:
        open_tab(name)
    wait_for(lambda: ready(name) if name in PORTS else running(name),
             20, f"{name} nicht bereit. Bitte CMD-Tab pruefen.")


def probe_lock():
    # Different launcher profiles may still write to the same measurement folder.
    from rolling import STATE
    return lock("musicx-beat-probe", STATE.parent)


def probe_running():
    if running("stream_probe") or running("manual-stream_probe"):
        return True
    with probe_lock() as acquired:
        return not acquired


def resume_probe():
    import stream_probe
    import dashboard
    with lock("launcher") as acquired:
        if not acquired or probe_running():
            return False
        latest = stream_probe.latest_series()
        if not latest:
            return False
        _, seen, target, source = latest
        if seen >= (target or 10) or dashboard.live_info().get("stream_start_iso8601") != source:
            return False
        launch_tab("stream_probe", resume=True)
        return probe_running()


def wait_for(check, seconds, message):
    deadline = time.monotonic() + seconds
    while not check():
        if time.monotonic() >= deadline:
            raise RuntimeError(message)
        time.sleep(.4)


def worker(name):
    import dashboard
    import player
    import live_check
    with lock(name) as acquired:
        if not acquired:
            return 1
        stop = HOME / (name + ".stop")
        if name == "live_check":
            def interrupted():
                for _ in range(60):
                    if stop.exists():
                        return True
                    time.sleep(1)
                return stop.exists()

            return live_check.managed(interrupted)
        handler = dashboard.Monitor if name == "dashboard" else player.Listener
        with dashboard.ThreadingHTTPServer(("127.0.0.1", PORTS[name]), handler) as server:
            if name == "dashboard":
                threading.Thread(target=dashboard.monitor, daemon=True).start()
            server.timeout = .5
            while not stop.exists():
                server.handle_request()
        return 0


def occupied(port):
    with socket.socket() as probe:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return True
        return False


def ready(name):
    try:
        url = f"http://127.0.0.1:{PORTS[name]}/"
        with build_opener(ProxyHandler({})).open(url, timeout=2) as response:
            title = response.read(4096).split(b"<title>", 1)[-1].split(b"</title>", 1)[0]
            return (response.url == url and title.startswith(b"MusiCX") and
                    (b"Dashboard" if name == "dashboard" else b"Live Radio") in title)
    except OSError:
        return False


def launch(name):
    if name in PORTS and occupied(PORTS[name]):
        if not ready(name):
            raise RuntimeError(f"Port {PORTS[name]} belegt. Bitte Dienst pruefen.")
        print(name, "laeuft bereits.")
        return
    if running(name):
        print(name, "bereits gestartet.")
        return
    (HOME / (name + ".stop")).unlink(missing_ok=True)
    log = HOME / (name + ".log")
    with log.open("ab") as out:
        child = subprocess.Popen([sys.executable, "-u", __file__, name], cwd=ROOT,
                                 stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def started():
        if child.poll() is not None:
            raise RuntimeError(f"{name} beendet. Details in {log}")
        return ready(name) if name in PORTS else running(name)

    wait_for(started, 20, f"{name} nicht bereit. Details in {log}")
    print(name, "gestartet.", log)


def containers():
    result = subprocess.run(["docker", "ps", "--filter",
                             "label=com.docker.compose.project=musicx-pilot", "-q", "--no-trunc"],
                            capture_output=True, text=True, timeout=10, check=True)
    return sorted(result.stdout.split())


def docker_ready():
    try:
        containers()
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False


def smart():
    import dashboard
    try:
        return dashboard.live_info().get("server_name") in ("MusiCX Smart", "MusiCX Adaptive")
    except (OSError, ValueError, KeyError, TypeError):
        return False


def start(check, tabs=False, reuse=False):
    if not reuse:
        ensure_docker()
    for name, port in PORTS.items():
        if occupied(port) and not ready(name):
            raise RuntimeError(f"Port {port} belegt. Bitte Dienst pruefen.")
    if reuse:
        print("01 Sender laeuft bereits.")
    else:
        ensure_sender()
    start_services(check, tabs)


def ensure_docker():
    if not docker_ready():
        desktop = Path(os.environ["ProgramFiles"]) / "Docker/Docker/Docker Desktop.exe"
        print("Warte auf Docker Desktop ...")
        if desktop.is_file():
            subprocess.Popen([str(desktop)])
        wait_for(docker_ready, 120, "Docker Desktop nicht bereit. Linux-Engine und Zugriff pruefen.")


def ensure_sender():
    if containers() or occupied(18000):
        wait_for(smart, 15, "Vorhandenen Sender auf Port 18000 pruefen. Kein Neustart.")
        print("Smart-Stream laeuft bereits.")
    else:
        print("python pilot.py smart", flush=True)
        try:
            subprocess.run([sys.executable, "pilot.py", "smart"], cwd=ROOT, check=True)
        finally:
            # pilot.py may have restored a test signal after a failed startup.
            (HOME / "containers").write_text(" ".join(containers()), encoding="ascii")
        wait_for(smart, 30, "Smart-Stream nicht bereit.")


def start_services(check, tabs):
    spawn = launch_tab if tabs else launch
    for name in PORTS:
        ensure_watchdog(name)
        spawn(name)
    if tabs:
        print("Dashboard:", DASHBOARD)
        try:
            os.startfile(DASHBOARD)
        except OSError as error:
            print("Standardbrowser konnte nicht gestartet werden:", error)
    if check:
        start_checks(tabs, spawn)
    print("Dashboard  http://127.0.0.1:18081/#dashboard")
    print("Player     http://127.0.0.1:18082/")
    print("Kompakt    http://127.0.0.1:18082/embed")
    print("Stream     http://127.0.0.1:18000/musicx.mp3")


def start_checks(tabs, spawn):
    checks = ("live_check", "stream_probe") if tabs else ("live_check",)
    missing = []
    for name in checks:
        active = probe_running() if name == "stream_probe" else running(name) or running("manual-" + name)
        if not active:
            missing.append(name)
    for name in checks:
        if name not in missing:
            print(TITLES[name], "laeuft bereits.")
    if missing:
        import live_check
        wait_for(live_check.sample, 60, "Noch kein messbarer Smart-Stream.")
    errors = []
    for name in missing:
        try:
            spawn(name)
        except (OSError, RuntimeError) as error:
            errors.append(str(error))
    if errors:
        raise RuntimeError(" / ".join(errors))


def adaptive_live():
    import dashboard
    try:
        return bool(dashboard.live_info().get("adaptive"))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def adaptive_tabs():
    with lock("launcher") as acquired:
        if not acquired:
            raise RuntimeError("Ein Start oder Stopp laeuft bereits.")
        start(False, tabs=True, reuse=smart())
        if not adaptive_live() and not running("adaptive") and not running("manual-adaptive"):
            launch_tab("adaptive")
    # The dashboard watchdog needs the same lock while the bridge prepares Icecast.
    if not adaptive_live():
        def online():
            if adaptive_live():
                return True
            if not running("adaptive") and not running("manual-adaptive"):
                raise RuntimeError("Adaptive Quelle beendet. Tab 06 pruefen.")
            return False
        wait_for(online, 480, "Hauptquelle noch nicht adaptiv. Tab 06 pruefen.")
    with lock("launcher") as acquired:
        if not acquired or not adaptive_live():
            raise RuntimeError("Start der Messungen pausiert. Hauptquelle und Dienste pruefen.")
        start_checks(True, launch_tab)


def ensure_watchdog(name):
    if running("manual-" + name) or (not running(name) and occupied(PORTS[name])):
        return
    if running("watchdog"):
        (HOME / (name + ".watch")).touch()
        return
    (HOME / "watchdog.stop").unlink(missing_ok=True)
    for key in PORTS:
        for suffix in (".restart", ".watch", ".failed"):
            (HOME / (key + suffix)).unlink(missing_ok=True)
        if running(key) and not running("manual-" + key):
            (HOME / (key + ".watch")).touch()
    (HOME / (name + ".watch")).touch()
    with (HOME / "watchdog.log").open("ab") as log:
        subprocess.Popen([sys.executable, "-u", __file__, "watchdog"], cwd=ROOT,
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    wait_for(lambda: running("watchdog"), 8, "Watchdog nicht bereit. Siehe watchdog.log.")


def service_status():
    active = running("watchdog") and not (HOME / "watchdog.stop").exists()
    result = {"active": active}
    for name in PORTS:
        managed = running(name) and not running("manual-" + name)
        pending = (HOME / (name + ".restart")).exists()
        failed = (HOME / (name + ".failed")).exists()
        managed = managed and (not active or (HOME / (name + ".watch")).exists())
        result[name] = ("pending" if pending and active else "failed" if failed and active
                        else "managed" if managed else "external" if running("manual-" + name) else "offline")
    return result


def request_restart(name):
    if name == "dashboard":
        request = HOME / "dashboard.restart"
    elif name == "player":
        request = HOME / "player.restart"
    else:
        return False
    with lock("launcher") as acquired:
        if not acquired:
            return False
        status = service_status()
        if not status["active"] or status[name] != "managed" or "pending" in status.values():
            return False
        request.touch(exist_ok=False)
        return True


def supervise(name, attempts):
    request = HOME / (name + ".restart")
    failed = HOME / (name + ".failed")
    if running("manual-" + name):
        request.unlink(missing_ok=True)
        failed.unlink(missing_ok=True)
        attempts.clear()
        return
    if running(name) and not request.exists() and ready(name):
        failed.unlink(missing_ok=True)
        return
    now = time.monotonic()
    attempts[:] = [t for t in attempts if now - t < 300]
    if not request.exists() and attempts and (len(attempts) >= 3 or now-attempts[-1] < 5*len(attempts)):
        return
    with lock("launcher") as acquired:
        if not acquired or (HOME / "watchdog.stop").exists() or running("manual-" + name):
            return
        try:
            if request.exists():
                attempts.clear()
            attempts.append(now)
            if running(name):
                if not request.exists() and ready(name):
                    return
                (HOME / (name + ".stop")).touch()
                wait_for(lambda: not running(name), 15, f"{name} reagiert nicht.")
            if occupied(PORTS[name]):
                raise RuntimeError("Port belegt")
            if len(attempts) == 1:
                launch_tab(name)
            else:
                launch(name)  # A broken Terminal must not prevent recovery.
            if not running(name) or not ready(name):
                raise RuntimeError("Start nicht bestätigt")
            failed.unlink(missing_ok=True)
            print(time.ctime(), name, "bereit")
        except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
            print(time.ctime(), name, exc)
            failed.touch()
        finally:
            request.unlink(missing_ok=True)


def supervise_check(attempts):
    marker = HOME / "live_check.watch"
    if not marker.is_file() or running("live_check"):
        return
    if running("manual-live_check") or (HOME / "live_check.stop").exists():
        marker.unlink(missing_ok=True)
        return
    now = time.monotonic()
    attempts[:] = [t for t in attempts if now-t < 300]
    if len(attempts)>=3 or attempts and now-attempts[-1]<15:
        return
    with lock("launcher") as acquired:
        if not acquired or (HOME / "watchdog.stop").exists() or not marker.is_file():
            return
        if running("live_check") or running("manual-live_check") or (HOME / "live_check.stop").exists():
            return
        attempts.append(now)
        print(time.ctime(), "Dauertest unterbrochen. Prüfe Fortsetzung.")
        launch("live_check")


def watchdog():
    with lock("watchdog") as acquired:
        if not acquired:
            return
        watched = {}
        check_attempts = []
        while not (HOME / "watchdog.stop").exists():
            for name in PORTS:
                marker = HOME / (name + ".watch")
                if marker.exists():
                    watched.setdefault(name, [])
                if running("manual-" + name):
                    watched.pop(name, None)
                    marker.unlink(missing_ok=True)
                    (HOME / (name + ".restart")).unlink(missing_ok=True)
                if name in watched:
                    try:
                        supervise(name, watched[name])
                    except OSError as exc:
                        print(time.ctime(), name, exc)
            try:
                supervise_check(check_attempts)
            except (OSError, RuntimeError) as exc:
                print(time.ctime(), "Dauertest", exc)
            time.sleep(2)


def legacy_check_active():
    """Only replace a recent timestamp-only writer, never a valid series."""
    import json
    from rolling import STATE
    path = max(STATE.parent.glob("live-check-*.jsonl"), key=lambda p: p.stat().st_mtime, default=None)
    if not path or path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
        return False
    lines = path.read_text(encoding="utf8").splitlines()
    if len(lines) < 2:
        return False
    try:
        a, b = map(json.loads, lines[-2:])
    except ValueError:
        return False
    return (all(isinstance(row, dict) and set(row) == {"time"} and type(row["time"]) is int
                for row in (a, b)) and 0 < b["time"]-a["time"] <= 90 and 0 <= time.time()-b["time"] <= 90)


def repair_check():
    import live_check
    if running("manual-live_check"):
        raise RuntimeError("Manueller Dauertest bleibt aktiv.")
    status = live_check.latest()
    if status["state"] == "failed":
        if running("live_check") or (HOME / "live_check.watch").exists():
            raise RuntimeError("Messung noch aktiv oder vom Watchdog vorgemerkt.")
        sample = live_check.sample()
        if not sample or sample.get("fallback") or sample.get("ms", 0) < live_check.TARGET:
            raise RuntimeError("Hauptquelle mit mindestens 48 Stunden Reserve erforderlich.")
        print("Fehlversuch bleibt erhalten. Starte neue Messreihe in Tab 04.")
        launch_tab("live_check")

        def fresh():
            current = live_check.latest()
            return (current["state"] == "running" and current.get("file")
                    and current["file"] != status["file"]
                    and current["last"].get("ms", 0) >= live_check.TARGET)

        wait_for(fresh, 20, "Keine neue gueltige Messreihe. Tab 04 pruefen.")
        return
    legacy = status["state"] == "missing" and set(status.get("last", {})) == {"time"}
    if status["state"] not in ("absent", "stale") and not legacy:
        print("Keine veraltete Messreihe. Dauertest bleibt unveraendert.")
        return
    if not live_check.sample():
        raise RuntimeError("Stream nicht messbar. Dauertest bleibt unveraendert.")
    if running("live_check"):
        if (HOME / "live_check.watch").exists() or not legacy_check_active():
            raise RuntimeError("Laufender Dauertest nicht eindeutig veraltet.")
        (HOME / "live_check.stop").touch()
        try:
            wait_for(lambda: not running("live_check"), 20, "Dauertest reagiert nicht.")
        except RuntimeError:
            (HOME / "live_check.stop").unlink(missing_ok=True)
            raise
    launch_tab("live_check")
    wait_for(lambda: live_check.latest()["state"] in ("running", "fallback"),
             20, "Neuer Messpunkt fehlt. Tab 04 pruefen.")


def restart_dashboard():
    if running("manual-dashboard") or (occupied(PORTS["dashboard"]) and not running("dashboard")):
        raise RuntimeError("Dashboard separat gestartet. Bitte nur dort Strg+C und python dashboard.py ausfuehren.")
    ensure_watchdog("dashboard")
    if running("dashboard"):
        (HOME / "dashboard.stop").touch()
        wait_for(lambda: not running("dashboard"), 20, "Dashboard reagiert nicht.")
        wait_for(lambda: not ready("dashboard"), 6, "Dashboard ist noch aktiv.")
    launch_tab("dashboard")
    (HOME / "dashboard.restart").unlink(missing_ok=True)
    os.startfile("http://127.0.0.1:18081/#system")


def stop():
    (HOME / "watchdog.stop").touch()
    (HOME / "live_check.watch").unlink(missing_ok=True)
    wait_for(lambda: not running("watchdog"), 10, "Watchdog reagiert nicht.")
    pending = []
    for name in ("adaptive", *reversed(SERVICES), "tab-dashboard", "tab-player"):
        if running(name):
            (HOME / (name + ".stop")).touch()
            pending.append(name)
    for name in pending:
        wait_for(lambda: not running(name), 105 if name == "stream_probe" else 20,
                 f"{name} reagiert nicht.")
        print(name, "beendet.")
    marker = HOME / "containers"
    if marker.exists():
        ids = marker.read_text(encoding="ascii").split()
        active = containers()
        if active and set(active).issubset(ids):
            subprocess.run([sys.executable, "pilot.py", "down"], cwd=ROOT, check=True)
        elif active:
            print("Extern gestarteter Sender bleibt aktiv.")
        marker.unlink()
    print("Verwaltete Dienste beendet. Manuell gestartete Dienste bleiben aktiv.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("start", "stop", "tabs", "adaptive-tabs", "pilot", "status", "restart-dashboard", "repair-check", "watchdog", *PORTS, "live_check"))
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--live-check", action="store_true")
    args = parser.parse_args()
    if args.action == "watchdog":
        return watchdog()
    if args.action == "adaptive-tabs":
        return adaptive_tabs()
    if args.action in SERVICES:
        if args.watch and args.action in PORTS:
            return watch(args.action)
        return worker(args.action)
    with lock("launcher") as acquired:
        if not acquired:
            raise RuntimeError("Ein Start oder Stopp laeuft bereits.")
        if args.action == "tabs":
            if smart():
                start(True, tabs=True, reuse=True)
                return
            if occupied(18000):
                wait_for(smart, 15, "Vorhandenen Sender auf Port 18000 pruefen. Kein Neustart.")
                start(True, tabs=True, reuse=True)
                return
            # Release the launcher lock before handing off to the new sender tab.
        elif args.action == "repair-check":
            repair_check()
        elif args.action == "restart-dashboard":
            restart_dashboard()
        elif args.action == "status":
            for name in PORTS:
                attach(name)
        elif args.action == "pilot":
            start(True, tabs=True)
        elif args.action == "start":
            start(args.live_check)
        elif args.action == "stop":
            stop()
    if args.action == "tabs":
        open_tab("pilot")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"MusiCX: {error}")
