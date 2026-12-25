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


def publish(folder, plan, root, mode, history, recent=(), *, validate=None, smart=False):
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
    snapshot = json.dumps(dict(folder=str(folder), tracks=public, mode=mode, history=history, recent=recent))
    if validate is None:
        atomic(folder/"rotation.m3u", playlist)
        atomic(STATE, snapshot)
        return
    # Stage media first. The playout cursor sees the new list only after validation.
    changes = {}
    if smart:
        import smartmix
        cache = json.loads(smartmix.CACHE.read_bytes()) if smartmix.CACHE.exists() else {}
        verified = {t["id"]: cache[t["id"]] for t in plan if t["id"] in cache
                    and cache[t["id"]].get("stamp") == t["stamp"]
                    and cache[t["id"]].get("size") == t["size"]}
        pairs = smartmix.plan_pairs(public, verified)
        mix = folder/"mix.json"
        prior = json.loads(mix.read_bytes()) if mix.exists() else {}
        for left, right in zip(public[:3], public[1:4]):
            key = smartmix.media(left)
            if prior.get(key, {}).get("next") == smartmix.media(right):
                pairs[key] = prior[key]
            else:
                pairs.pop(key, None)
        changes[mix] = json.dumps(pairs)
    changes[STATE] = snapshot
    changes[folder/"rotation.m3u"] = playlist
    previous = {path: path.read_text(encoding="utf8") if path.exists() else None for path in changes}
    validate()
    written = []
    try:
        for path, value in changes.items():
            atomic(path, value)
            written.append(path)
    except OSError:
        for path in reversed(written):
            if previous[path] is None:
                path.unlink(missing_ok=True)
            else:
                atomic(path, previous[path])
        raise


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


def reorder(edit, live):
    """Apply an explicit local edit only against the exact announced rotation."""
    import smartmix
    if not isinstance(edit, dict):
        raise ValueError("invalid edit")
    base, ids = edit.get("base"), edit.get("ids")
    for values, limit in ((base, 12), (ids, 40)):
        if (not isinstance(values, list) or not 4 <= len(values) <= limit
                or any(not isinstance(v, str) or not re.fullmatch("[a-f0-9]{24}", v) for v in values)
                or len(set(values)) != len(values)):
            raise ValueError("invalid ids")
    if base[:4] != ids[:4] or not edit.get("session"):
        raise ValueError("protected queue")
    if not lock.acquire(blocking=False):
        raise RuntimeError("busy")
    try:
        state = load()
        def check():
            info = live()
            if (not info.get("live") or info.get("server_name") not in ("MusiCX Smart", "MusiCX Radio")
                    or info.get("stream_start_iso8601") != edit["session"]
                    or info.get("current", {}).get("id") != base[0]
                    or [t["id"] for t in info.get("radio", {}).get("preview", [])] != base):
                raise RuntimeError("stale queue")
            return info["server_name"]

        station = check()
        smart = station == "MusiCX Smart"
        tracks = state["tracks"]
        start = next((i for i,t in enumerate(tracks) if t["id"] == base[0]), -1)
        if start < 0 or [t["id"] for t in tracks[start:start+12]] != base:
            raise RuntimeError("stale rotation")
        pool, root = pool_data()
        lookup = {t["id"]:t for t in pool}
        mode = state["mode"]
        profiles = {t["id"]:t["profile"] for t in tracks}
        tail = [t["id"] for t in tracks[start+len(base):] if t["id"] not in ids]
        prefix = []
        for uid in ids+tail:
            t = lookup.get(uid)
            if (not t or not t.get("bpm") or t["ms"] < 30000 or not dj.artists(t)
                    or not re.fullmatch(r"(?:[1-9]|1[0-2])[AB]", t.get("key") or "")):
                raise ValueError("invalid track")
            prefix.append(dict(t, profile=profiles.get(uid, profile_at(datetime.now().hour, mode))))
        history = (state["history"]+[dj.identity(t) for t in tracks[:start]])[-75:]
        recent = (state.get("recent", [])+tracks[:start])[-dj.GAP:]
        removed = [dj.identity(t) for t in tracks[start:start+len(base)] if t["id"] not in ids]
        plan = build(pool, prefix, mode, time.time(), hours=51.5 if smart else 49,
                     history=history+removed, previous=recent)
        def validate():
            if check() != station or load() != state:
                raise RuntimeError("changed while copying")
        with smartmix.guard:
            publish(Path(state["folder"]), plan, root, mode, history, recent, validate=validate, smart=smart)
        return len(plan)
    finally:
        lock.release()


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
