"""Optional read-only TagStudioSX waveform cache adapter (waveform.py v1)."""
import hashlib
import json
import os
from pathlib import Path

from music_library import syncsafe


def audio_key(path):
    size = path.stat().st_size
    with path.open("rb") as stream:
        header = stream.read(10)
        start = 10 + syncsafe(header[6:10]) if header[:3] == b"ID3" else 0
        end = size
        if size >= 128:
            stream.seek(-128,2)
            if stream.read(3) == b"TAG":
                end -= 128
        if end <= start:
            raise ValueError("Kein Audio")
        length = end-start
        # Non-security identifier for the TagStudioSX cache.
        digest = hashlib.sha1(f"v1:{length}:".encode(),usedforsecurity=False)
        stream.seek(start)
        digest.update(stream.read(min(65536,length)))
        if length>65536:
            stream.seek(end-65536)
            digest.update(stream.read(65536))
    return digest.hexdigest()[:32]


def lookup(path, root=None):
    try:
        root = root or Path(os.environ.get("MUSICX_WAVE",Path.home()/"TagStudio/cache/wave"))
        key = audio_key(path)
        entry = root/key[:2]/(key+".json")
        if entry.stat().st_size>2000000:
            return None
        beat = json.loads(entry.read_text(encoding="utf8"))["beat"]
        bpm,first,conf = (float(beat[k]) for k in ("bpm","first","conf"))
        if 40<=bpm<=300 and 0<=first<60 and 0<=conf<=1:
            return dict(bpm=bpm, first=first, conf=conf, source="TagStudioSX")
    except (ValueError,OSError,KeyError,TypeError):
        pass
    return None
