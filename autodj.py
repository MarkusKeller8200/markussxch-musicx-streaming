"""Plan a closed harmonic rotation for the private MusiCX pilot."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random
import re
import shutil
import tempfile

import music_library as library
from mp3_duration import length_ms

FADE = 4000
GAP = 6
PLAN = library.CACHE.with_name("rotation.json")


def harmonic(a, b):
    return (a[:-1] == b[:-1] or
            (a[-1] == b[-1] and abs(int(a[:-1])-int(b[:-1])) in (1, 11)))


def compatible(a, b):
    return abs(a["bpm"]-b["bpm"]) <= 4 and harmonic(a["key"], b["key"])


def artists(track):
    return {v.strip().casefold() for v in re.split(
        r"\s+(?:feat\.?|ft\.?|x|vs\.?|&|/)\s+|,\s*", track["artist"], flags=re.I) if v.strip()}


def identity(t):
    title = re.sub(r"[\[(].*?[\])]", "", t["title"]).strip().casefold()
    return title or t["id"]


def rotate(tracks, hours=4, seed=None):
    rng = random.Random(seed)
    pool = [t for t in tracks if t.get("bpm") and t["ms"] >= 30000 and artists(t)
            and re.fullmatch(r"(?:[1-9]|1[0-2])[AB]", t["key"])]
    credits = {t["id"]: artists(t) for t in pool}
    titles = {t["id"]: identity(t) for t in pool}
    if len(pool) < 2*GAP+1:
        raise ValueError("Zu wenige Titel für die Wiederholungssperre")
    for _ in range(24):
        first = rng.choice(pool)
        plan = [first]
        used = {titles[first["id"]]}
        duration = first["ms"] - FADE
        while len(plan) < len(pool):
            blocked = set().union(*(credits[t["id"]] for t in plan[-GAP:]))
            candidates = [t for t in pool if titles[t["id"]] not in used
                          and not blocked & credits[t["id"]] and compatible(plan[-1], t)]
            if not candidates:
                break
            if len(plan) >= 2*GAP:
                closing = [t for t in candidates if duration+t["ms"]-FADE >= hours*3600000
                           and compatible(t, first)]
                for t in closing:
                    trial = plan + [t]
                    if all(not credits[trial[i]["id"]] & credits[trial[i-j]["id"]]
                           for i in range(GAP) for j in range(i+1, GAP+1)):
                        return trial
            # Prefer the same genre, but allow a change. Steer towards the first
            # track near the end so the last-to-first transition also fits.
            def score(t):
                distance = abs(int(t["key"][:-1])-int(first["key"][:-1]))
                home = (min(distance, 12-distance) + abs(t["bpm"]-first["bpm"])/3
                        + (t["key"][-1] != first["key"][-1]))
                return (rng.random() * 4 + (t["genre"] != plan[-1]["genre"]) +
                        home * (4 if duration >= hours * 2800000 else .1))
            selected = min(candidates, key=score)
            plan.append(selected)
            used.add(titles[selected["id"]])
            duration += selected["ms"] - FADE
    raise ValueError("Kein geschlossener Plan innerhalb der Regeln gefunden")


def checked(t, root):
    path = Path(t["path"]).resolve(strict=True)
    if not path.is_relative_to(root) or path.suffix.lower() != ".mp3":
        raise ValueError("Ungültiger Medienpfad")
    stat = path.stat()
    if (stat.st_size, stat.st_mtime_ns) != (t["size"], t["stamp"]):
        raise ValueError("Katalog veraltet")
    return path


def measure_library(details=False):
    data = library.load()
    if not data["tracks"]:
        raise ValueError("Zuerst Musikbibliothek einlesen")
    root = Path(data["root"]).resolve(strict=True)
    def measure(track):
        try:
            ms, method = length_ms(checked(track, root))
            extra = {}
            if details:
                import dj_tags
                extra = dj_tags.read(checked(track, root), ms)
            return dict(track, key=library.camelot(track["key"]), ms=ms, timing=method, **extra)
        except (OSError, ValueError):
            return None
    with ThreadPoolExecutor(4) as pool:
        tracks = [t for t in pool.map(measure, data["tracks"]) if t]
    print(f"{len(tracks)} von {len(data['tracks'])} Dateien mit MPEG-Laufzeit", flush=True)
    return tracks, root


def plan_rotation(seed=None):
    tracks, root = measure_library()
    return rotate(tracks, seed=seed), root


def stage():
    tracks, root = plan_rotation()
    if shutil.disk_usage(PLAN.parent).free < sum(t["size"] for t in tracks) + 2*1024**3:
        raise OSError("Zu wenig Platz für den lokalen Musikpuffer")
    folder = Path(tempfile.mkdtemp(prefix="mix-", dir=PLAN.parent))
    try:
        names = []
        for i, t in enumerate(tracks):
            name = f"{i:03d}.mp3"
            shutil.copyfile(checked(t, root), folder / name)
            checked(t, root)
            if (folder / name).stat().st_size != t["size"]:
                raise OSError("Unvollständige Kopie")
            names.append("/music/" + name)
        (folder / "rotation.m3u").write_text("\n".join(names)+"\n", encoding="utf8")
        with tempfile.NamedTemporaryFile("w", dir=PLAN.parent, delete=False, encoding="utf8") as tmp:
            json.dump({"folder": str(folder), "tracks": library.public_catalog({"tracks": tracks, "skipped": 0})["tracks"]}, tmp)
        os.replace(tmp.name, PLAN)
    except Exception:
        shutil.rmtree(folder)
        raise
    print(f"{len(tracks)} Titel für Auto-DJ bereit", flush=True)
    return folder


if __name__ == "__main__":
    rotation, _ = plan_rotation(13)
    print("Titel:", len(rotation), "Sekunden:", sum(t["ms"]-FADE for t in rotation)//1000,
          "Max. BPM-Differenz:", max(abs(t["bpm"]-rotation[i-1]["bpm"]) for i,t in enumerate(rotation)))
