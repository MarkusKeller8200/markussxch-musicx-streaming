"""Import an explicitly selected directory through the private Core API."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json
import os
import secrets
import sys
import subprocess

import music_library
import smartmix
import time

from station_api import MAX, digest, encode
from station_node import request


def keys(path):
    with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as f:
        for name in ("MXT_SENDER","MXT_ADMIN","MXT_WORKER","MUSICX_SOURCE"):
            print(name+"="+secrets.token_hex(24),file=f)


def arrange(pool):
    # Nearest tagged tempo first. The sender needs no access to the analysis cache.
    remaining=list(pool.values())
    ordered=[]
    while remaining:
        previous = ordered[-1][1].get("bpm") if ordered else None
        index = 0 if not previous else min(range(len(remaining)), key=lambda i:
            abs((remaining[i][1].get("bpm") or 1000)-previous))
        ordered.append(remaining.pop(index))
    for (a,track,x),(b,following,y) in zip(ordered,ordered[1:]+ordered[:1]):
        pair = smartmix.planned(track,following,x,y)
        if pair:
            start,end,fade = (round(pair[k]*1000) for k in ("start","end","fade"))
            if (0<=start<=following["ms"]//4 and track["ms"]*3//4<=end<=track["ms"]
                    and 0<fade<=min(15000,end//4,following["ms"]//4)):
                a.update(out_ms=end,overlap_next_ms=fade)
                b.update(in_ms=start)
    return [item for item,_,_ in ordered]


def schedule(sequence, target_ms=49*3600000):
    entries = []
    elapsed = 0
    if not sequence or target_ms <= 0:
        raise ValueError("empty programme")
    for i in range(10000):
        item = sequence[i % len(sequence)]
        step = item["out_ms"]-item["in_ms"]-item["overlap_next_ms"]
        if step <= 0:
            raise ValueError("invalid transition")
        entries.append(dict(item,entry_id="e"+str(i)))
        elapsed += step
        if elapsed >= target_ms:
            break
    elapsed += entries[-1]["overlap_next_ms"]
    entries[-1]["overlap_next_ms"]=0
    if elapsed < target_ms:
        raise ValueError("reserve too short at 10000 entries, use longer tracks")
    return entries,elapsed


def publish(folder, fetch=request):
    files = sorted(p for p in folder.rglob("*") if p.suffix.lower()==".mp3" and p.is_file())
    pool = {}
    for f in files:
        if f.is_symlink() or not f.resolve().is_relative_to(folder.resolve()) or not 0<f.stat().st_size<=MAX:
            raise ValueError("invalid media")
        data = f.read_bytes()
        sha = digest(data)
        if sha in pool:
            continue
        result = json.loads(fetch("PUT","/v1/media/"+sha,data,"worker"))
        ms = result["duration_ms"]
        if ms < 2000:
            raise ValueError("use tracks of at least 2 seconds")
        track = dict(track_id=sha[:24],sha256=sha,duration_ms=ms,schema_version="0.1")
        fetch("PUT","/v1/tracks/"+track["track_id"],encode(track),"worker")
        tags = music_library.read_track(f,allow_filename=False)
        tags.update(ms=ms,cues=tags.get("cues") or [])
        analysis = None
        if tags.get("bpm") and ms>=30000:
            try:
                analysis = smartmix.analyse(f,tags)
            except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError):
                pass
        item = dict(track_id=track["track_id"],sha256=sha,in_ms=0,out_ms=ms,
                    title=tags.get("title","")[:120],artist=tags.get("artist","")[:120],
                    overlap_next_ms=min(4000,ms//4))
        pool[sha] = (item,tags,analysis)
    if not pool:
        raise ValueError("empty playlist")
    sequence = arrange(pool)
    for item,following in zip(sequence,sequence[1:]+sequence[:1]):
        item['overlap_next_ms'] = min(item['overlap_next_ms'], (following['out_ms']-following['in_ms'])//2)
    entries,elapsed = schedule(sequence)
    station = os.environ.get("MXT_STATION","local")
    plan = dict(schema_version="0.1",station_id=station,revision=int(time.time()*1000),
                starts_at=(datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat(timespec="seconds"),
                entries=entries)
    body = encode(plan)
    if len(body)>4*1024*1024:
        raise ValueError("plan exceeds 4 MiB, use longer tracks or shorter metadata")
    fetch("PUT",f"/v1/stations/{station}/plans/latest",body,"admin")
    print(len(entries),"entries,",round(elapsed/3600000,2),"hours")
    return plan


if __name__=="__main__":
    if sys.argv[1]=="--keys":
        keys(sys.argv[2])
    else:
        publish(Path(sys.argv[1]))
