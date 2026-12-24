"""Local MP3 inbox. No changes to the source catalogue, queue or radio buffer."""
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import threading
from contextlib import closing
from functools import lru_cache
from pathlib import Path

import mp3_check
import mp3_duration
import audio_analysis
import music_library as library

ROOT = Path.home() / "Music" / "MusiCX" / "Import"
LIMIT = 64 * 1024 * 1024
writer = threading.Lock()
reader = threading.Lock()
QUALITY = library.CACHE.with_name("quality-v1.sqlite3")


class Duplicate(ValueError):
    pass


def inspect_mp3(path):
    track = library.read_track(path, allow_filename=False)
    report = mp3_check.check(path, track=track)
    missing = list(report["missing_or_unreadable"])
    if "key" not in missing and not re.fullmatch(r"(?:[1-9]|1[012])[AB]", library.camelot(track["key"])):
        missing.append("key")
    if "bpm" not in missing and not 65 <= track["bpm"] <= 200:
        missing.append("bpm")
    track["ms"] = report["duration_ms"]
    if not 0 < track["ms"] <= 24*3600*1000:
        raise ValueError("duration")
    grade = "red" if set(missing).intersection(("title", "artist", "bpm", "key")) else (
        "yellow" if missing else "green")
    track["check"] = dict(grade=grade, missing=missing, grid=report["grid_source"],
                          cues=report["cue_count"], downbeat=report["confirmed_downbeat"])
    return track


def public(track):
    row = library.public_catalog(dict(tracks=[track], skipped=0))["tracks"][0]
    return dict(row, check=track["check"], imported=True)


@lru_cache(maxsize=4096)
def indexed(path, size, stamp):
    # Size and mtime invalidate cached metadata if a local copy is replaced.
    return dict(inspect_mp3(path), id=path.stem)


def find(uid):
    if not re.fullmatch("[a-f0-9]{24}", uid):
        raise ValueError()
    path = ROOT / (uid+".mp3")
    if path.is_symlink() or path.resolve(strict=True).parent != ROOT.resolve(strict=True):
        raise ValueError()
    stat = path.stat()
    if not path.is_file() or stat.st_size > LIMIT:
        raise ValueError()
    return indexed(path, stat.st_size, stat.st_mtime_ns)


def listing():
    tracks, skipped = [], 0
    for path in sorted(ROOT.glob("*.mp3")):
        try:
            tracks.append(find(path.stem))
        except (OSError, ValueError, IndexError):
            skipped += 1
    rows = [public(t) for t in tracks]
    try:
        audio_analysis.attach(QUALITY, tracks, rows)
    except sqlite3.Error:
        # The MP3s and their embedded tags remain readable without the optional index.
        return dict(tracks=rows, skipped=skipped, analysisUnavailable=True)
    return dict(tracks=rows, skipped=skipped)


def analyse_track(uid, imported):
    if imported:
        track = find(uid)
        path = Path(track["path"])
    else:
        catalog = library.load()
        track = next(t for t in catalog["tracks"] if t["id"] == uid)
        path = Path(track["path"]).resolve(strict=True)
        if path.suffix.lower() != ".mp3" or not path.is_relative_to(Path(catalog["root"]).resolve(strict=True)):
            raise ValueError("path")
        duration, _ = mp3_duration.length_ms(path)
        track = dict(track, ms=duration)
    return audio_analysis.cached(QUALITY,track,path)


def original_track(catalog, track):
    path = Path(track["path"]).resolve(strict=True)
    if path.suffix.lower() != ".mp3" or not path.is_relative_to(Path(catalog["root"]).resolve(strict=True)):
        raise ValueError()
    parsed = inspect_mp3(path)
    if (parsed["size"], parsed["stamp"]) != (track["size"], track["stamp"]):
        return dict(grade="error", missing=["changed"])
    return parsed["check"]


def quality_catalog():
    catalog = library.load()
    result = library.public_catalog(catalog)
    if QUALITY.is_file():
        try:
            audio_analysis.attach(QUALITY, catalog["tracks"], result["tracks"])
            with closing(sqlite3.connect(QUALITY, timeout=1)) as db:
                cached = {uid:(size, stamp, payload) for uid, size, stamp, payload in
                          db.execute("SELECT uid,size,stamp,payload FROM quality")}
            for track, row in zip(catalog["tracks"], result["tracks"]):
                entry = cached.get(track["id"])
                if entry and entry[:2] == (track["size"], track["stamp"]):
                    check = audio_analysis.cached_object(entry[2])
                    if (check and check.get("grade") in ("green","yellow","red","error")
                            and isinstance(check.get("missing"),list)
                            and all(isinstance(k,str) for k in check["missing"])):
                        row["check"] = check
        except (sqlite3.Error, ValueError):
            pass  # The original catalogue stays usable without the quality cache.
    return result


def check_batch(ids):
    if not 1 <= len(ids) <= 8 or any(not re.fullmatch("[a-f0-9]{24}", uid) for uid in ids):
        raise ValueError()
    catalog = library.load()
    tracks = {track["id"]:track for track in catalog["tracks"]}
    results, entries = {}, []
    for uid in dict.fromkeys(ids):
        track = tracks.get(uid)
        if not track:
            results[uid] = dict(grade="error", missing=["changed"])
            continue
        try:
            check = original_track(catalog, track)
        except (OSError, ValueError, IndexError):
            check = dict(grade="error", missing=["unreadable"])
        results[uid] = check
        entries.append((uid, track["size"], track["stamp"], json.dumps(check)))
    QUALITY.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(QUALITY, timeout=2)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS quality (uid TEXT PRIMARY KEY,size INTEGER,stamp INTEGER,payload TEXT)")
        db.executemany("INSERT OR REPLACE INTO quality VALUES (?,?,?,?)", entries)
    return results


def check_duplicate(catalog, size, digest):
    for track in catalog["tracks"]:
        if track["size"] != size:
            continue
        path = Path(track["path"]).resolve(strict=True)
        if path.suffix.lower() != ".mp3" or not path.is_relative_to(Path(catalog["root"]).resolve(strict=True)):
            raise OSError("Catalog path unavailable")
        with path.open("rb") as source:
            fingerprint = hashlib.sha256()
            for chunk in iter(lambda: source.read(256*1024), b""):
                fingerprint.update(chunk)
            if fingerprint.hexdigest() == digest:
                raise Duplicate()


def receive(source, size):
    if not 0 < size <= LIMIT:
        raise ValueError("size")
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        path = Path(temp)/"track.mp3"
        digest = hashlib.sha256()
        remaining = size
        with path.open("xb") as out:
            while remaining:
                chunk = source.read(min(remaining, 256*1024))
                if not chunk:
                    raise ValueError("short upload")
                out.write(chunk)
                digest.update(chunk)
                remaining -= len(chunk)
        uid = digest.hexdigest()[:24]
        dest = ROOT/(uid+".mp3")
        if dest.exists():
            raise Duplicate()
        track = inspect_mp3(path)
        check_duplicate(library.load(), size, digest.hexdigest())
        # Publish the complete file atomically, without replacing an existing path.
        try:
            if os.name == "nt":
                os.rename(path, dest)  # Windows refuses an existing destination.
            else:
                os.link(path, dest)
        except FileExistsError as exc:
            raise Duplicate() from exc
        return public(dict(track, id=uid))
