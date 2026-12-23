"""Local rolling playout. All times are host-local, duration in milliseconds."""
from datetime import datetime
import json
import os
import random
import re
import shutil
import tempfile
import threading
import time
from pathlib import Path

import autodj as dj
import music_library as library

STATE = dj.PLAN.with_name("rolling.json")
TIMINGS = STATE.with_name("timings.json")
PROFILES = {"auto": None, "soft": 119, "day": 124, "club": 128}
HOUR = 3600000
lock = threading.Lock()
status = {"busy": False, "message": ""}


def profile_at(hour, mode):
    if mode != "auto":
        return mode
    return "soft" if 2 <= hour < 9 else "day" if 9 <= hour < 18 else "club"


def duration(plan):
    return sum(t["ms"]-dj.FADE for t in plan)


def build(pool, prefix, mode, start, hours=49, seed=None, history=(), previous=()):
    rng = random.Random(seed)
    pool = [t for t in pool if t.get("bpm") and t["ms"] >= 30000 and dj.artists(t)
            and re.fullmatch(r"(?:[1-9]|1[0-2])[AB]", t["key"])]
    identities = {t["id"]: dj.identity(t) for t in pool}
    credits = {t["id"]: dj.artists(t) for t in pool}
    for attempt in range(12):
        plan = list(prefix)
        used = {dj.identity(t) for t in plan} | set(history)
        elapsed = duration(plan)
        while elapsed < hours * HOUR:
            when = datetime.fromtimestamp(start + elapsed / 1000)
            profile = profile_at(when.hour, mode)
            target = PROFILES[profile]
            blocked = set().union(*(credits[t["id"]] for t in (list(previous)+plan[-dj.GAP:])[-dj.GAP:]))
            last = plan[-1] if plan else None
            candidates = (t for t in pool if identities[t["id"]] not in used
                          and not blocked & credits[t["id"]] and (not last or dj.compatible(last,t)))
            def score(t):
                bpm = t["grid"]["bpm"] if t.get("grid") else t["bpm"]
                return abs(target-bpm)*.65 + rng.random()*5 + int(bool(last and t["genre"] != last["genre"]))
            choice = min(candidates, key=score, default=None)
            if not choice:
                break
            plan.append(dict(choice, profile=profile))
            used.add(identities[choice["id"]])
            elapsed += choice["ms"]-dj.FADE
        else:
            return plan
    raise ValueError("Zu wenige kompatible Titel")


def atomic(path, data):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf8") as out:
        out.write(data)
    try:
        os.replace(out.name, path)
    finally:
        Path(out.name).unlink(missing_ok=True)


def pool_data():
    data = library.load()
    root = Path(data["root"]).resolve(strict=True)
    old = {}
    if TIMINGS.exists():
        old = {t["id"]: t for t in json.loads(TIMINGS.read_text(encoding="utf8"))}
    if not old or len(old) != len(data["tracks"]) or any(
        "outro_ms" not in old.get(t["id"],{}) or
        "energy_cues" not in old.get(t["id"],{}) or
        old.get(t["id"],{}).get("stamp") != t["stamp"] or
        old[t["id"]]["size"] != t["size"] for t in data["tracks"]):
        tracks, root = dj.measure_library(True)
        atomic(TIMINGS, json.dumps(tracks))
        return tracks, root
    return list(old.values()), root


def publish(folder, plan, root, mode, history, recent=()):
    missing = [t for t in plan if not (folder / (t["id"]+".mp3")).exists()]
    if shutil.disk_usage(folder).free < sum(t["size"] for t in missing)+2*1024**3:
        raise OSError("Zu wenig Speicher")
    for i, t in enumerate(missing):
        status["message"] = f"Musik wird gepuffert · {i+1} / {len(missing)}"
        dest = folder / (t["id"]+".mp3")
        tmp = dest.with_suffix(".part")
        shutil.copyfile(dj.checked(t, root), tmp)
        dj.checked(t, root)
        if tmp.stat().st_size != t["size"]:
            raise OSError("Kopie unvollständig")
        tmp.replace(dest)
    public = library.public_catalog({"tracks":plan, "skipped":0})["tracks"]
    for row, t in zip(public, plan):
        row.update(profile=t["profile"], grid=t.get("grid"), cues=t.get("cues",[]))
        row["energy_cues"] = t.get("energy_cues",[])
        if t.get("outro_ms") is not None:
            row["outro_ms"] = t["outro_ms"]
    playlist = "".join("/music/"+t["id"]+".mp3\n" for t in plan)
    atomic(folder/"rotation.m3u", playlist)
    atomic(STATE, json.dumps(dict(folder=str(folder), tracks=public, mode=mode, history=history, recent=recent)))


def load():
    return json.loads(STATE.read_text(encoding="utf8"))


def prepare(mode="auto"):
    pool, root = pool_data()
    plan = build(pool, [], mode, time.time())
    folder = Path(tempfile.mkdtemp(prefix="radio-", dir=STATE.parent))
    if os.name != "nt":
        folder.chmod(0o755)
    try:
        publish(folder, plan, root, mode, [])
    except Exception:
        shutil.rmtree(folder)
        raise
    return folder


def refill(uid, mode=None, smart=False):
    state = load()
    tracks = state["tracks"]
    index = next(i for i,t in enumerate(tracks) if t["id"] == uid)
    if not index and mode is None and not smart:
        return
    pool, root = pool_data()
    lookup = {t["id"]:t for t in pool}
    keep = tracks[index:index+4] if mode else tracks[index:]
    prefix = [dict(lookup[t["id"]], profile=t["profile"]) for t in keep]
    history = (state["history"] + [dj.identity(t) for t in tracks[:index]])[-75:]
    mode = mode or state["mode"]
    previous = (state.get("recent", []) + tracks[:index])[-dj.GAP:]
    try:
        plan = build(pool, prefix, mode, time.time(), hours=51.5 if smart else 49, history=history, previous=previous)
    except ValueError:
        plan = build(pool, prefix[:max(4,len(prefix)-30)], mode, time.time(),
                     hours=51.5 if smart else 49, history=history, previous=previous)
    publish(Path(state["folder"]), plan, root, mode, history, previous)


def launch(uid, mode=None, smart=False):
    if not lock.acquire(blocking=False):
        return False
    status.update(busy=True, message="Berechne Programm …")
    def work():
        try:
            refill(uid, mode, smart)
            if smart:
                import smartmix
                smartmix.run()
            status["message"] = "Programm aktualisiert"
        except Exception:
            status["message"] = "Plan unverändert. Bibliothek und Speicher prüfen."
        finally:
            status["busy"] = False
            lock.release()
    threading.Thread(target=work, daemon=True).start()
    return True


if __name__ == "__main__":
    tracks, _ = pool_data()
    plan = build(tracks, [], "auto", time.time(), seed=14)
    print(len(plan), duration(plan)/HOUR, sum(t["size"] for t in plan)/1e9)
    print([round(sum(t["bpm"] for t in plan if t["profile"] == p) /
                 max(1,sum(t["profile"] == p for t in plan)), 1) for p in ("soft","day","club")])
