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
    started = time.monotonic()
    if estimate is not None and "result" in job:
        result = job["result"]
        if digest(encode([source,estimate,result])) == job.get("result_checksum"):
            if result:
                tags["bpm"] = tags.get("bpm") or result["bpm"]
            return result
    if estimate is None:
        estimate = audio_analysis.analyse(path, tags.get("bpm"), ms)
        if digest(path.read_bytes()) != sha:
            raise ValueError("media changed during analysis")
    result = None
    if (estimate.get("audioCheck") or {}).get("status") == "ok":
        measured = smartmix.library_info(tags, estimate)
        if measured:
            tags["bpm"] = measured["bpm"]
            result = smartmix.verify_grid(path, tags, measured)
        elif tags.get("bpm"):
            result = smartmix.analyse(path,tags)
    if target:
        target.parent.mkdir(exist_ok=True, parents=True)
        atomic_bytes(target, encode(dict(source=source, analysis=estimate, result=result,
            checksum=digest(encode([source,estimate])),
            result_checksum=digest(encode([source,estimate,result])),
            seconds=round(time.monotonic()-started,3))))
    return result
