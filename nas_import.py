"""Synology library service. No write access to the music share."""
import json
import os
from pathlib import Path
import stat
import socket
import subprocess
import time

import publish_plan as radio
from station_api import atomic_bytes, MAX

PRIVATE = Path("/private")
MUSIC = Path("/music")
METER = Path("/data/progress.json")
CACHE = PRIVATE/"checks-v1.json"
STATE = PRIVATE/"auto-v1.json"


def read(path):
    try:
        return json.loads(path.read_bytes())
    except (FileNotFoundError, ValueError):
        return {}


def save(path, obj):
    atomic_bytes(path, json.dumps(obj).encode())


def show(phase, done, total, skipped=0, remaining=0):
    save(METER, dict(phase=phase, done=done, total=total, errors=skipped,
                     conflicts=0, remaining=remaining, at=int(time.time())))


def prepare():
    os.umask(0o077)
    path = PRIVATE/"keys"
    if not path.exists():
        stage = PRIVATE/"keys.new"
        if not stage.exists():
            radio.keys(stage)
        os.replace(stage, path)
    values = dict(line.split("=", 1) for line in path.read_text().splitlines())
    save(Path("/coreauth/keys.json"), {k: values[k] for k in ("MXT_WORKER", "MXT_ADMIN", "MXT_SENDER")})
    save(Path("/senderauth/keys.json"), {k: values[k] for k in ("MXT_SENDER", "MUSICX_SOURCE")})
    atomic_bytes(Path("/sourceauth/source"), values["MUSICX_SOURCE"].encode())
    os.environ.update({k: values[k] for k in ("MXT_WORKER", "MXT_ADMIN")})
    os.environ["MXT_JOBS"] = str(PRIVATE/"jobs")
    (PRIVATE/"jobs").mkdir(exist_ok=True)
    (PRIVATE/"tones").mkdir(exist_ok=True)
    for hz, name in [(330, "backup.mp3"), (440, "tones/a.mp3"), (660, "tones/b.mp3")]:
        if not (PRIVATE/name).exists():
            data = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi",
                "-i", f"sine=frequency={hz}:duration=32", "-af", "volume=0.15",
                "-metadata", f"title=Pruefton {hz} Hz", "-f", "mp3", "pipe:1"])
            atomic_bytes(PRIVATE/name, data)
    for directory in ("/senderauth", "/sourceauth"):
        atomic_bytes(Path(directory)/"backup.mp3", (PRIVATE/"backup.mp3").read_bytes())
    atomic_bytes(PRIVATE/"nas-ready", b"ok")


def stamp(path):
    info = path.lstat()
    if stat.S_ISREG(info.st_mode):
        return [info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def scan(root):
    files = {}

    def fail(error):
        raise error

    for base, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = [d for d in dirs if not d.startswith((".", "@", "#recycle"))
                   and not (Path(base)/d).is_symlink()]
        for name in names:
            if name.startswith(".") or not name.lower().endswith(".mp3"):
                continue
            path = Path(base)/name
            sig = stamp(path)
            if sig and path.resolve().is_relative_to(root):
                files[str(path)] = sig
    return files


def valid(path):
    try:
        raw = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,duration", "-of", "json", path],
            timeout=30, stderr=subprocess.DEVNULL)
        meta = json.loads(raw)["streams"][0]
        if meta["codec_name"] != "mp3" or float(meta["duration"]) < 2:
            return False
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", path,
                        "-map", "0:a:0", "-f", "null", "-"], check=True, timeout=600,
                       stderr=subprocess.DEVNULL)
        return True
    except (ValueError, IndexError, KeyError, subprocess.SubprocessError):
        return False


def count(files, cache):
    known = [cache[f][1] for f, sig in files.items() if cache.get(f, [None])[0] == sig]
    return len(known), known.count(False)


EARLY = PRIVATE/"early-v1.json"


def interim(files, cache, selected, bad):
    """Extend the first rotation in batches. Never shrink an established library."""
    previous = read(EARLY)
    size = max(20, 2*previous.get("n", 0))
    if len(selected) < size or size >= len(files) or time.time()-previous.get("at", 0) < 300:
        return
    save(CACHE, cache)
    try:
        plan = publish(files, selected[:size], early=True, bad=bad)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print("Intermediate plan deferred:", type(error).__name__, flush=True)
        return
    save(EARLY, dict(n=size, revision=plan["revision"], at=time.time()))


def inspect_files(files, cache, first=False):
    done, bad = count(files, cache)
    show("1/2 · MP3-Prüfung", done, len(files), bad)
    selected = []
    # Resume with previously validated files before starting any new decodes.
    for f, sig in sorted(files.items(), key=lambda pair: cache.get(pair[0], [None])[0] != pair[1]):
        if cache.get(f, [None])[0] == sig:
            if cache[f][1]:
                selected.append(Path(f))
                if first and len(selected) % 20 == 0:
                    interim(files, cache, selected, bad)
            continue
        path = Path(f)
        ok = 0 < sig[1] <= MAX and valid(path)
        if stamp(path) != sig:
            raise ValueError("file changed")
        cache[f] = [sig, ok]
        done += 1
        bad += int(not ok)
        if ok:
            selected.append(path)
            if first and len(selected) % 20 == 0:
                interim(files, cache, selected, bad)
        if done % 20 == 0:
            save(CACHE, cache)
        show("1/2 · MP3-Prüfung", done, len(files), bad)
    save(CACHE, {f: cache[f] for f in files})
    return [Path(f) for f in files if cache[f][1]]


def publish(files, selected, *, early=False, bad=0):
    status = dict(done=0, remaining=0, phase="Prüfen")
    skipped = bad if early else len(files) - len(selected)
    label = "Zwischenplan · " if early else "2/2 · Import und Analyse · "

    def report(**fields):
        status.update(fields)
        show(label + status["phase"], status["done"],
             len(selected), skipped, status["remaining"])

    def guarded(method, url, *args, **kwargs):
        if method == "PUT" and url.endswith("/plans/latest"):
            if any(stamp(p) != files[str(p)] for p in selected):
                raise ValueError("media changed during import")
        return radio.request(method, url, *args, **kwargs)

    return radio.build(MUSIC, guarded, report, selected=selected, early=early, nas_rotation=True)


def renewal_seconds(plan):
    # Use actual net duration including cues and overlaps. Leave a quarter of the
    # surplus for processing, synchronisation and delayed track handover.
    duration = sum(e["out_ms"] - e["in_ms"] - e["overlap_next_ms"]
                   for e in plan["entries"]) // 1000
    return min(36*3600, max(0, (duration - 48*3600) * 3 // 4))


def due(last, files, now):
    if files != last.get("files"):
        return True
    # Upgrade a legacy 49 h plan once, even when the library is unchanged.
    interval = last.get("renew_after", 0 if last.get("imported") else 36*3600)
    age = now - last.get("at", 0)
    return age < 0 or age >= interval


def watch():
    previous = None
    stable = 0
    cache = read(CACHE)
    last = read(STATE)
    while True:
        try:
            files = scan(MUSIC)
            if previous != files:
                previous = files
                stable = 0
                done, bad = count(files, cache)
                show("Warte auf stabile Dateien" if files else "Ordner leer", done, len(files), bad)
            else:
                stable += 1
            if not files and not last and not (PRIVATE/"imported").exists():
                # Core depends on our ready marker and starts after this container.
                try:
                    socket.create_connection(("core", 8080), timeout=2).close()
                except OSError:
                    time.sleep(3)
                    continue
                radio.publish(PRIVATE/"tones")
                atomic_bytes(PRIVATE/"imported", b"ok")
            if files and stable >= 2:
                if due(last, files, time.time()):
                    selected = inspect_files(files, cache, first=not last.get("imported"))
                    interval = renewal_seconds(publish(files, selected)) if selected else 36*3600
                    updated = dict(files=files, at=time.time(), imported=len(selected),
                                   renew_after=interval)
                    save(STATE, updated)
                    last = updated
                known, skipped = count(files, cache)
                n = last.get("imported", known - skipped)
                show("Abgeschlossen" if n else "Keine gültigen MP3s", n, n or len(files), len(files)-n)
        except Exception as error:
            print("Import retry:", type(error).__name__, flush=True)
            old = read(METER)
            show("Fehler · erneuter Versuch in 2 Minuten", old.get("done", 0),
                 old.get("total", 0), old.get("errors", 0))
            time.sleep(90)
        time.sleep(30)


if __name__ == "__main__":
    prepare()
    watch()
