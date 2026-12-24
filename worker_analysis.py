"""Reusable local analysis. Only derived plan times travel to the sender."""
import json
import os
from pathlib import Path
import time

import audio_analysis
import smartmix
from station_api import atomic_bytes, digest, encode

VERSION = "audio-1"


def analyse(path, sha, tags):
    ms = tags["ms"]
    if ms < 30000:
        return None
    root = os.environ.get("MXT_JOBS")
    target = Path(root)/(sha+".json") if root else None
    source = dict(version=VERSION, sha256=sha, ms=ms, bpm=tags.get("bpm"))
    estimate = None
    if target and target.exists():
        try:
            job = json.loads(target.read_bytes())
            value = audio_analysis.cached_object(encode(job["analysis"]))
            if (job["source"] == source and job["checksum"] == digest(encode([source,value]))
                    and audio_analysis.valid_analysis(value)):
                estimate = value
        except (ValueError, TypeError, KeyError, OSError, RecursionError):
            pass
    if estimate is None:
        start = time.monotonic()
        estimate = audio_analysis.analyse(path, tags.get("bpm"), ms)
        if digest(path.read_bytes()) != sha:
            raise ValueError("media changed during analysis")
        if target:
            target.parent.mkdir(exist_ok=True, parents=True)
            atomic_bytes(target, encode(dict(source=source, analysis=estimate,
                checksum=digest(encode([source,estimate])), seconds=round(time.monotonic()-start,3))))
    if estimate.get("audioCheck",{}).get("status") != "ok":
        return None
    measured = smartmix.library_info(tags, estimate)
    if measured:
        tags["bpm"] = measured["bpm"]
        return smartmix.verify_grid(path, tags, measured)
    return smartmix.analyse(path,tags) if tags.get("bpm") else None
