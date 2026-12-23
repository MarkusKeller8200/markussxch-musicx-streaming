"""Opt-in loopback bridge from the existing test encoder to the pilot Icecast."""
import base64
import json
import math
import os
from pathlib import Path
import secrets
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import uuid
import wave
from contextlib import contextmanager
from http.client import HTTPException

import dashboard
import musicx_launcher as launcher
import rolling
import stream_probe

ROOT = Path(__file__).resolve().parent
LOCAL = "127.0.0.1"
STUDIO = f"http://{LOCAL}:{dashboard.PORT}"
MOUNT = "/musicx.mp3"
CLIENT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
ERRORS = (OSError, HTTPException, ValueError, KeyError, RuntimeError)


def read_json(url):
    with CLIENT.open(url, timeout=3) as response:
        return json.load(response)


def credentials(key):
    return "Basic "+base64.b64encode(("source:"+key).encode()).decode()


def metadata(port, key, title):
    query = urllib.parse.urlencode(dict(mount=MOUNT, mode="updinfo", song=title, charset="UTF-8"))
    request = urllib.request.Request(f"http://{LOCAL}:{port}/admin/metadata?"+query)
    request.add_unredirected_header("Authorization", credentials(key))
    with CLIENT.open(request, timeout=2) as response:
        if b"<return>1</return>" not in response.read(8192):
            raise RuntimeError("Titelübertragung abgelehnt")


def current(clock, seconds):
    for window in clock["windows"]:
        if seconds < window["zero"] + window["plan"]["fade"]:
            return window["tracks"][0]
    raise RuntimeError("Kein gültiges Titelpaar")


def relay(port, key, stop, sent):
    # No re-encoding. Establish a healthy input before taking over the public mount.
    query = "?listen="+str(uuid.uuid4())
    with CLIENT.open(STUDIO+"/musicx-test.mp3"+query, timeout=4) as stream:
        if stream.headers.get_content_type() != "audio/mpeg":
            raise RuntimeError("Kein MP3-Eingang")
        block = stream.read(24000)
        if len(block) != 24000:
            raise RuntimeError("Unvollständiger Eingang")
        def timeline():
            value = read_json(STUDIO+"/api/status"+query).get("listenerClock")
            if not value:
                raise RuntimeError("Keine Zeitachse")
            return value
        clock = timeline()
        start = clock["start"]
        if start is None:
            raise RuntimeError("Keine Senderzeit")
        current(clock, start)
        with socket.create_connection((LOCAL, port), timeout=4) as sock:
            header = (f"SOURCE {MOUNT} HTTP/1.0\r\nAuthorization: {credentials(key)}\r\n"
                      "Content-Type: audio/mpeg\r\nIce-Name: MusiCX Adaptive\r\n"
                      "Ice-Public: 0\r\nIce-Bitrate: 192\r\n"
                      "Ice-Audio-Info: bitrate=192;samplerate=44100;channels=2\r\n\r\n")
            sock.sendall(header.encode("ascii"))
            with sock.makefile("rb") as reply:
                if b" 200 " not in reply.readline(512):
                    raise RuntimeError("Icecast hat die Quelle abgelehnt")
            offset = 0
            previous = None
            refresh = 0
            while not stop.is_set():
                if not block:
                    raise RuntimeError("Eingang beendet")
                if offset >= refresh:
                    if offset:
                        clock = timeline()
                        if clock["start"] != start:
                            raise RuntimeError("Zeitachse gewechselt")
                    refresh = offset+5*24000
                track = current(clock, start+offset/24000)
                sock.sendall(block)
                if sent is not None:
                    sent.extend(block)
                    del sent[:-24000*10]
                offset += len(block)
                if previous != track["id"]:
                    metadata(port, key, track["artist"]+" - "+track["title"])
                    previous = track["id"]
                block = stream.read(4096)


def compose(project, port, key, folder, *args):
    env = dict(os.environ, MUSICX_SOURCE=key, MUSICX_DJ_DIR=str(folder),
               MUSICX_PORT=str(port), MUSICX_STATION="MusiCX Smart")
    subprocess.run(["docker", "compose", "-p", project, "-f", "compose.yaml",
                    "-f", "compose.dj.yaml", "-f", "compose.adaptive.yaml", *args],
                   check=True, cwd=ROOT, env=env)


def up(*stack):
    compose(*stack, "up", "--build", "-d", "--wait", "--wait-timeout", "120")


@contextmanager
def temporary_source(port, key):
    stop, sent, errors = threading.Event(), bytearray(), []
    def publish():
        try:
            relay(port, key, stop, sent)
        except Exception as exc:
            errors.append(exc)
    thread = threading.Thread(target=publish, daemon=True)
    thread.start()
    try:
        yield sent
    finally:
        stop.set()
        thread.join(10)
    if thread.is_alive() or errors:
        raise RuntimeError("Probequelle nicht stabil") from (errors[0] if errors else None)


def verify_switch(listener, port, key):
    # Keep ONE HTTP connection through loss and return of the primary source.
    for attempt in range(2):
        with temporary_source(port, key) as sent:
            data = listener.read(6*24000)
            if len(data) != 6*24000 or data[-8192:] not in sent:
                raise RuntimeError("Hauptquelle am Hörer nicht nachgewiesen")
        if not attempt:
            data = listener.read(6*24000)
            if len(data) != 6*24000:
                raise RuntimeError("Hörverbindung abgebrochen")
            pcm = stream_probe.decode(data)[-2*stream_probe.RATE:]
            crossings = sum(a <= 0 < b for a,b in zip(pcm, pcm[1:]))
            if len(pcm) != 2*stream_probe.RATE or abs(crossings-880)>12 or max(pcm)-min(pcm)<500:
                raise RuntimeError("Ersatzton fehlt")


def fixture(folder):
    Path(folder).chmod(0o755)
    second = b"".join(struct.pack("<h", round(4000*math.sin(math.tau*440*i/44100)))*2
                      for i in range(44100))
    with wave.open(str(Path(folder, "440.wav")), "wb") as out:
        out.setparams((2, 2, 44100, 0, "NONE", "PCM"))
        out.writeframes(second*90)
    Path(folder, "rotation.m3u").write_text("/music/440.wav\n", encoding="utf8")


def rehearse():
    port, key = 18003, secrets.token_hex(24)
    with tempfile.TemporaryDirectory() as folder:
        fixture(folder)
        stack = ("musicx-check-"+secrets.token_hex(4), port, key, folder)
        try:
            up(*stack)
            with CLIENT.open(f"http://{LOCAL}:{port}"+MOUNT, timeout=10) as listener:
                verify_switch(listener, port, key)
        finally:
            compose(*stack, "down")


def post(path, action):
    request = urllib.request.Request(STUDIO+"/api/"+path, data=b"",
                                     headers={"Origin":STUDIO, "X-MusiCX":action})
    with CLIENT.open(request, timeout=6):
        pass


def ensure_dashboard():
    if read_json(STUDIO+"/api/status").get("adaptiveReady") and "manualStop" in read_json(STUDIO+"/api/test-channel"):
        return
    if read_json(STUDIO+"/api/services").get("dashboard") != "managed":
        raise RuntimeError("Dashboard aktualisieren und Testsender erneut starten")
    print("Dashboard und Testsender werden für die neue Senderanzeige neu gestartet.", flush=True)
    post("test-channel/stop", "test-channel")
    for _ in range(40):
        if read_json(STUDIO+"/api/test-channel")["status"] == "off":
            break
        time.sleep(.25)
    else:
        raise RuntimeError("Testsender noch aktiv")
    post("services/dashboard/restart", "restart")
    for _ in range(45):
        time.sleep(1)
        try:
            ready = read_json(STUDIO+"/api/status").get("adaptiveReady")
        except ERRORS:
            continue
        if ready:
            post("test-channel/start", "test-channel")
            for _ in range(30):
                time.sleep(1)
                if read_json(STUDIO+"/api/test-channel")["status"] == "live":
                    return
            break
    raise RuntimeError("Dashboard oder Testsender nicht bereit. Hauptsender unverändert.")


class Recovery:
    """Limit worker starts during a fault. The backup stays on air during retries."""
    def __init__(self):
        self.attempts = []

    def ready(self, channel, now):
        if channel["status"] == "live":
            return True
        # Never infer consent from a missing flag on an older dashboard.
        if channel["status"] not in ("off", "error") or channel.get("manualStop") is not False:
            return False
        self.attempts = [t for t in self.attempts if now-t < 300]
        if len(self.attempts)<3 and (not self.attempts or now-self.attempts[-1]>=30):
            self.attempts.append(now)
            post("test-channel/recover", "test-channel")
        return False


def run(activate):
    if not activate:
        return prepare(False)
    if launcher.running("adaptive") or launcher.running("manual-adaptive"):
        print("Adaptive Übertragung bereits gestartet.")
        return
    with launcher.service("adaptive") as stopped:
        if read_json(STUDIO+"/api/status").get("adaptive"):
            print("Adaptiver Hauptsender läuft bereits. Keine Änderung.")
            return
        return prepare(True, stopped)


def prepare(activate, stopped=lambda:False):
    try:
        subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], check=True)
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("Docker nicht erreichbar. Hauptsender unverändert.") from None
    channel = read_json(STUDIO+"/api/test-channel")
    if activate and channel["status"] in ("off","error"):
        post("test-channel/start", "test-channel")
        launcher.wait_for(lambda: read_json(STUDIO+"/api/test-channel")["status"]=="live",
                          45, "Testsender nicht bereit")
    elif channel["status"] != "live":
        raise RuntimeError("Zuerst den Testsender im Live-Studio starten")
    rehearse()
    print("Probe bestanden. Quelle, Ersatzton und Rückkehr am selben Hörer bestätigt.", flush=True)
    if not activate or stopped():
        return
    ensure_dashboard()
    folder = Path(rolling.load()["folder"]).resolve()
    if folder.parent != rolling.STATE.parent.resolve() or not folder.name.startswith("radio-") or not (folder/"mix.json").is_file():
        raise RuntimeError("Smart-Puffer fehlt")
    if read_json(STUDIO+"/api/test-channel")["status"] != "live":
        raise RuntimeError("Testsender nicht mehr aktiv")
    marker = launcher.HOME / "containers"
    managed = False
    if os.getenv("MUSICX_TAB") == "adaptive" and marker.exists():
        prior = launcher.containers()
        managed = bool(prior) and set(prior) == set(marker.read_text(encoding="ascii").split())
    print("Probe erfolgreich. Icecast wird jetzt kurz neu gestartet.", flush=True)
    key = secrets.token_hex(24)
    if stopped():
        return
    try:
        up("musicx-pilot", 18000, key, folder)
    except (subprocess.CalledProcessError, KeyboardInterrupt):
        subprocess.run([sys.executable, "pilot.py", "smart"], cwd=ROOT, check=True)
        raise
    print("Adaptive Übertragung aktivieren. Dieses Fenster offen lassen. Strg+C lässt Liquidsoap weiterlaufen.", flush=True)
    if managed:
        try:
            marker.write_text(" ".join(launcher.containers()), encoding="ascii")
        except (OSError,subprocess.SubprocessError):
            print("Container-Zuordnung nicht aktualisiert. Beim Stopp Docker prüfen.")
    recovery = Recovery()
    class Stop:
        def is_set(self):
            return stopped()
    try:
        while not stopped():
            try:
                if recovery.ready(read_json(STUDIO+"/api/test-channel"), time.monotonic()):
                    relay(18000, key, Stop(), None)
            except ERRORS as exc:
                print("Quelle unterbrochen. Liquidsoap als Ersatz vorgesehen.", type(exc).__name__, flush=True)
            for _ in range(10):
                if stopped():
                    return
                time.sleep(1)
    except KeyboardInterrupt:
        print("Adaptive Quelle beendet.")
