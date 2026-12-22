"""Local MP3 inbox. No changes to the source catalogue, queue or radio buffer."""
import hashlib
import os
import re
import tempfile
import threading
from functools import lru_cache
from pathlib import Path

import mp3_check
import music_library as library

ROOT = Path.home() / "Music" / "MusiCX" / "Import"
LIMIT = 64 * 1024 * 1024
writer = threading.Lock()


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
            tracks.append(public(find(path.stem)))
        except (OSError, ValueError, IndexError):
            skipped += 1
    return dict(tracks=tracks, skipped=skipped)


def original(uid):
    catalog = library.load()
    track = next(t for t in catalog["tracks"] if t["id"] == uid)
    path = Path(track["path"]).resolve(strict=True)
    if path.suffix.lower() != ".mp3" or not path.is_relative_to(Path(catalog["root"]).resolve(strict=True)):
        raise ValueError()
    return inspect_mp3(path)["check"]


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
