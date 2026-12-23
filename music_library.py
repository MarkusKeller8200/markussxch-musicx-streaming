"""Local, read-only ID3 catalogue. Only the generated index is written."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

CACHE = (Path.home() / "AppData/Local/Temp" if os.name == "nt"
         else Path.home() / ".cache") / "MusiCX" / "catalog-v1.json"


def syncsafe(data):
    if any(n > 127 for n in data):
        raise ValueError("ID3 size")
    return sum(n << (7 * i) for i, n in enumerate(reversed(data)))


def frames(file, *, extra=()):
    header = file.read(10)
    if len(header) != 10 or header[:3] != b"ID3" or header[3] not in (3, 4):
        raise ValueError("ID3 version")
    version = header[3]
    size = syncsafe(header[6:10])
    if size > 32 * 1024**2 or header[5] & 128:
        raise ValueError("ID3 encoding")
    data = file.read(size)
    if len(data) != size:
        raise ValueError("Short tag")
    pos = 0
    if header[5] & 64:
        pos = syncsafe(data[:4]) if version == 4 else 4 + int.from_bytes(data[:4], "big")
    while pos + 10 <= size and data[pos]:
        key = data[pos:pos+4].decode("ascii")
        n = data[pos+4:pos+8]
        length = syncsafe(n) if version == 4 else int.from_bytes(n, "big")
        flags = data[pos+9]
        pos += 10
        if pos + length > size:
            raise ValueError("Short frame")
        if not flags and (key.startswith("T") or key in ("APIC", "GEOB") or key in extra):
            yield key, data[pos:pos+length], pos + 10
        pos += length


def camelot(key):
    key = key.strip().replace("♭", "b").replace("♯", "#")
    match = re.fullmatch(r"0?([1-9]|1[012])\s*([AB])", key.upper())
    if match:
        return "".join(match.groups())
    note = re.fullmatch(r"([A-Ga-g])([#b]?)\s*(maj(?:or)?|min(?:or)?|m|M)?", key)
    if not note:
        return key
    pitch, accidental, mode = note.groups()
    semitone = {"C":0, "D":2, "E":4, "F":5, "G":7, "A":9, "B":11}[pitch.upper()]
    semitone += {"":0, "#":1, "b":-1}[accidental]
    minor = mode in ("min", "minor", "m")
    return str((7 * semitone + (4 if minor else 7)) % 12 + 1) + ("A" if minor else "B")


def public_catalog(data):
    rows = []
    for entry in data["tracks"]:
        row = {k: entry[k] for k in ("id", "title", "artist", "album", "genre", "year", "bpm", "ms", "size")}
        row.update(cover=bool(entry["picture"]), key=camelot(entry["key"]))
        rows.append(row)
    return {"tracks": rows, "skipped": data["skipped"]}


def read_track(path, *, allow_filename=True):
    stat = path.stat()
    fields = {}
    picture = None
    with path.open("rb") as file:
        for key, raw, offset in frames(file):
            if not raw or key == "GEOB":
                continue
            if key == "APIC":
                end = raw.find(b"\0", 1)
                if end < 1 or end + 2 >= len(raw):
                    continue
                start = end + 2
                step = 2 if raw[0] in (1, 2) else 1
                while start < len(raw) and raw[start:start+step] != bytes(step):
                    start += step
                start += step
                mime = "image/jpeg" if raw.startswith(b"\xff\xd8\xff", start) else (
                    "image/png" if raw.startswith(b"\x89PNG\r\n\x1a\n", start) else None)
                if mime and (not picture or raw[end+1] == 3):
                    picture = [offset + start, len(raw) - start, mime]
                continue
            if len(raw) > 4096 or raw[0] > 3:
                continue
            text = raw[1:].decode(("latin1", "utf-16", "utf-16-be", "utf-8")[raw[0]],
                                  errors="replace").strip("\0 ")
            if key == "TXXX":
                key, _, text = text.partition("\0")
                key = "X:" + key.upper()
            fields[key] = text.replace("\0", " / ").strip()[:512]
    key = fields.get("TKEY") or fields.get("X:CAMELOT") or fields.get("X:INITIAL_KEY", "")
    bpm = fields.get("TBPM") or fields.get("X:FBPM", "")
    year = fields.get("TDRC") or fields.get("TYER", "")
    ms = fields.get("TLEN", "")
    return dict(id=hashlib.sha256(os.fsencode(str(path))).hexdigest()[:24],
                path=str(path), size=stat.st_size, stamp=stat.st_mtime_ns,
                title=fields.get("TIT2") or (path.stem if allow_filename else ""),
                artist=fields.get("TPE1", ""),
                album=fields.get("TALB", ""), genre=fields.get("TCON", ""),
                year=year[:4] if year[:4].isdigit() else "",
                key=key,
                bpm=float(bpm.replace(",", ".")) if re.fullmatch(r"\d{1,3}([.,]\d+)?", bpm) else None,
                ms=int(ms) if re.fullmatch(r"\d{1,9}", ms) else None, picture=picture)


def load(cache=CACHE):
    if not cache.exists():
        return {"tracks": [], "skipped": 0}
    return json.loads(cache.read_text(encoding="utf8"))


def scan(folder, cache=CACHE):
    root = folder.resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(root)
    previous = {t["path"]: t for t in load(cache)["tracks"]}
    paths = []
    def fail(error):
        raise error
    for directory, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = [d for d in dirs if (Path(directory) / d).resolve().is_relative_to(root)]
        paths.extend(Path(directory) / n for n in names if n.lower().endswith(".mp3"))
    if not paths:
        raise ValueError("Keine MP3-Dateien gefunden. Bisheriger Katalog bleibt erhalten.")

    def parse(p):
        try:
            if not p.resolve(strict=True).is_relative_to(root) or not p.is_file():
                return None
            old = previous.get(str(p))
            stat = p.stat()
            if old and (stat.st_size, stat.st_mtime_ns) == (old["size"], old["stamp"]):
                return old
            return read_track(p)
        except (OSError, ValueError, IndexError):
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        tracks = [t for t in pool.map(parse, sorted(paths)) if t]
    if not tracks:
        raise ValueError("Keine unterstützten Tags gefunden.")
    result = dict(root=str(root), tracks=tracks, skipped=len(paths)-len(tracks))
    cache.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf8", dir=cache.parent, delete=False) as tmp:
        json.dump(result, tmp, ensure_ascii=False)
    os.replace(tmp.name, cache)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    rows = scan(parser.parse_args().folder)
    songs = rows["tracks"]
    print(len(songs), "MP3,", rows["skipped"], "übersprungen")
    for field in ("artist", "genre", "year", "key", "bpm", "ms", "picture"):
        print(field, sum(bool(t[field]) for t in songs))
    print("Camelot", sum(bool(re.fullmatch(r"(?:[1-9]|1[0-2])[AB]", camelot(t["key"]))) for t in songs))
    print("Bytes", sum(t["size"] for t in songs))
