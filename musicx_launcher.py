"""Local Windows pilot lifecycle. No PID killing, no network control endpoint."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from urllib.request import build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parent
HOME = Path(os.getenv("LOCALAPPDATA", Path.home())) / "MusiCX" / "pilot"
PORTS = {"dashboard": 18081, "player": 18082}
SERVICES = (*PORTS, "live_check")


@contextmanager
def lock(name):
    # Released by the OS even after a crash or reboot.
    HOME.mkdir(parents=True, exist_ok=True)
    with (HOME / (name + ".lock")).open("a+b") as f:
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

            return live_check.main(interrupted)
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
        return dashboard.live_info().get("server_name") == "MusiCX Smart"
    except (OSError, ValueError, KeyError, TypeError):
        return False


def start(check):
    if not docker_ready():
        desktop = Path(os.environ["ProgramFiles"]) / "Docker/Docker/Docker Desktop.exe"
        print("Warte auf Docker Desktop ...")
        if desktop.is_file():
            subprocess.Popen([str(desktop)])
        wait_for(docker_ready, 120, "Docker Desktop nicht bereit. Linux-Engine und Zugriff pruefen.")
    for name, port in PORTS.items():
        if occupied(port) and not ready(name):
            raise RuntimeError(f"Port {port} belegt. Bitte Dienst pruefen.")
    if containers() or occupied(18000):
        wait_for(smart, 15, "Vorhandenen Sender auf Port 18000 pruefen. Kein Neustart.")
        print("Smart-Stream laeuft bereits.")
    else:
        print("Starte Smart-Stream ...")
        try:
            subprocess.run([sys.executable, "pilot.py", "smart"], cwd=ROOT, check=True)
        finally:
            # pilot.py may have restored a test signal after a failed startup.
            (HOME / "containers").write_text(" ".join(containers()), encoding="ascii")
        wait_for(smart, 30, "Smart-Stream nicht bereit.")
    for name in PORTS:
        launch(name)
    if check:
        import live_check
        wait_for(live_check.sample, 60, "Noch kein messbarer Smart-Stream.")
        launch("live_check")
    print("Dashboard  http://127.0.0.1:18081/#dashboard")
    print("Player     http://127.0.0.1:18082/")
    print("Kompakt    http://127.0.0.1:18082/embed")
    print("Stream     http://127.0.0.1:18000/musicx.mp3")


def stop():
    for name in reversed(SERVICES):
        if running(name):
            (HOME / (name + ".stop")).touch()
            wait_for(lambda: not running(name), 20, f"{name} reagiert nicht.")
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
    parser.add_argument("action", choices=("start", "stop", *SERVICES))
    parser.add_argument("--live-check", action="store_true")
    args = parser.parse_args()
    if args.action in SERVICES:
        return worker(args.action)
    with lock("launcher") as acquired:
        if not acquired:
            raise RuntimeError("Ein Start oder Stopp laeuft bereits.")
        if args.action == "start":
            start(args.live_check)
        else:
            stop()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"MusiCX: {error}")
