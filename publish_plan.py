"""Import an explicitly selected directory through the private Core API."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json
import os
import secrets
import sys
import subprocess

from local_playout import utc_ms, timeline
import dj_tags
import transfer
import worker_analysis
from station_api import atomic_bytes
from urllib.error import HTTPError
import music_library
import smartmix
import time

from station_api import MAX, digest, encode
from station_node import request


def keys(path):
    with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as f:
        for name in ("MXT_SENDER","MXT_ADMIN","MXT_WORKER","MUSICX_SOURCE"):
            print(name+"="+secrets.token_hex(24),file=f)


def rotation_mode():
    mode = os.getenv("MXT_AUTODJ", "smart")
    if mode not in ("smart", "path"):
        raise ValueError("Invalid MXT_AUTODJ")
    return mode


def arrange(pool):
    if rotation_mode() == "path":
        # Input order follows the sorted file paths. Keep standard fades and full cues.
        return [item for item, _, _ in pool.values()]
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


def with_set(block, catalog, sequence, target_ms=49*3600000):
    """One immutable block, then return to the automatic sequence at full length."""
    if (not isinstance(block, dict) or block.get("format") != "musicx-set-1"
            or not isinstance(block.get("tracks"), list) or not 1 <= len(block["tracks"]) <= 500):
        raise ValueError("invalid set")
    entries = []
    durations = {v["sha256"]:v["out_ms"] for v in catalog.values()}
    for i, row in enumerate(block["tracks"]):
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or row["id"] not in catalog:
            raise ValueError(f"missing track {i+1}")
        item = catalog[row["id"]]
        cuts = {key:row.get(key) for key in ("in_ms","out_ms","overlap_next_ms")}
        if any(type(v) is not int for v in cuts.values()) or cuts["overlap_next_ms"] > 15000:
            raise ValueError("invalid mix marks")
        entries.append(dict(item, **cuts, entry_id=f"set{i}"))
    plan = dict(schema_version="0.1", station_id="set", revision=1,
                starts_at=block.get("starts_at"), entries=entries)
    timeline(plan, "set", durations.__getitem__)
    elapsed = sum(e["out_ms"]-e["in_ms"]-e["overlap_next_ms"] for e in entries)
    # The final cue-out is exact. No overlap shortens the block at the boundary.
    first = next((i for i,t in enumerate(sequence) if t["sha256"] != entries[-1]["sha256"]), None)
    if first is None:
        raise ValueError("no different Auto-DJ track after set")
    rotation = sequence[first:]+sequence[:first]
    tail, length = schedule(rotation, max(1, target_ms-elapsed))
    length += tail[0]["in_ms"]
    tail[0]["in_ms"] = 0
    if len(entries)+len(tail)>10000:
        raise ValueError("too many entries")
    return entries+tail, elapsed+length


def publish(folder, fetch=request, *, block=None, inserts=None):
    jobs = os.getenv("MXT_JOBS")
    state = dict(done=0,total=0,remaining=0,errors=0,conflicts=0)
    def report(**fields):
        state.update(fields)
        if jobs:
            Path(jobs).mkdir(exist_ok=True, parents=True)
            atomic_bytes(Path(jobs)/"progress.json",encode(dict(state,at=int(time.time()))))
    try:
        plan = build(folder, fetch, report, block=block, inserts=inserts)
    except Exception as exc:
        report(phase="Fehler",errors=1,conflicts=int(isinstance(exc,HTTPError) and exc.code==409))
        raise
    report(phase="Übertragen",done=state["total"],remaining=0)
    return plan


def rotation_plan(sequence, plan, extend):
    """Prefer a longer NAS rotation without breaking short or metadata-heavy libraries."""
    for hours in ((96, 72, 58, 49) if extend else (49,)):
        try:
            entries, elapsed = schedule(sequence, hours*3600000)
        except ValueError:
            if hours == 49:
                raise
            continue
        if len(encode(dict(plan, entries=entries))) <= 4*1024*1024:
            return entries, elapsed
    raise ValueError("plan exceeds 4 MiB, use longer tracks or shorter metadata")


def build(folder, fetch, report, *, block=None, inserts=None, selected=None, early=False,
          nas_rotation=False):
    rotation_mode()
    candidates = folder.rglob("*") if selected is None else selected
    files = sorted(p for p in candidates if p.suffix.lower()==".mp3" and p.is_file())
    insert_files = {}
    if inserts is not None:
        from inserts import sources, compile_plan
        if block is not None:
            raise ValueError("sets and inserts require separate plans")
        insert_files = dict.fromkeys(sources(inserts,folder,files))
    pool = {}
    catalog = {}
    if block is not None and (not isinstance(block,dict) or utc_ms(block.get("starts_at")) <= time.time()*1000):
        raise ValueError("choose a future set")
    report(total=len(files),phase="Prüfen")
    for index,f in enumerate(files):
        report(done=index,phase="Prüfen",remaining=0)
        if f.is_symlink() or not f.resolve().is_relative_to(folder.resolve()) or not 0<f.stat().st_size<=MAX:
            raise ValueError("invalid media")
        data = f.read_bytes()
        sha = digest(data)
        name = f.relative_to(folder).as_posix()
        if name in insert_files:
            insert_files[name] = sha
        if sha in pool:
            if block is not None:
                catalog[music_library.read_track(f)["id"]] = dict(pool[sha][0])
            continue
        report(phase="Übertragung",remaining=len(data))
        receipt = transfer.upload(fetch,sha,data,lambda n: report(remaining=n))
        ms = receipt["duration_ms"]
        report(phase="Analyse",remaining=0)
        if ms < 2000:
            raise ValueError("use tracks of at least 2 seconds")
        track = dict(track_id=sha[:24],sha256=sha,duration_ms=ms,schema_version="0.1")
        tags = music_library.read_track(f,allow_filename=False)
        tags.update(ms=ms,**dj_tags.read(f,ms))
        if not tags.get("bpm") and tags["grid"]:
            tags["bpm"] = tags["grid"]["bpm"]
        analysis = None
        if not early and ms>=30000:
            try:
                analysis = worker_analysis.analyse(f,sha,tags)
            except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError):
                pass
        if digest(f.read_bytes()) != sha:
            raise ValueError("source changed")
        if analysis:
            period = 60/analysis["bpm"]
            track["analysis"] = dict(version=worker_analysis.VERSION,bpm=analysis["bpm"],
                intro=analysis["intro"],outro=min(analysis["outro"],ms/1000),
                phase_in=analysis["in"]["phase"]%period,phase_out=analysis["out"]["phase"]%period)
        if receipt.get("track_checksum") != digest(encode(track)):
            fetch("PUT","/v1/tracks/"+track["track_id"],encode(track),"worker")
        item = dict(track_id=track["track_id"],sha256=sha,in_ms=0,out_ms=ms,
                    title=tags.get("title","")[:120],artist=tags.get("artist","")[:120],
                    overlap_next_ms=min(4000,ms//4))
        catalog[tags["id"]] = dict(item)
        pool[sha] = (item,tags,analysis)
    material = {name:dict(pool[sha][0]) for name,sha in insert_files.items()}
    for sha in set(insert_files.values()):
        pool.pop(sha)
    if not pool:
        raise ValueError("empty playlist")
    sequence = [item for item, _, _ in pool.values()] if early else arrange(pool)
    for item,following in zip(sequence,sequence[1:]+sequence[:1]):
        item['overlap_next_ms'] = min(item['overlap_next_ms'], (following['out_ms']-following['in_ms'])//2)
    if inserts is not None:
        start = inserts.get("starts_at",(datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat(timespec="seconds"))
        if utc_ms(start)<=time.time()*1000:
            raise ValueError("insert plan start elapsed during import")
        def missed(number,reason):
            print(json.dumps(dict(event="spot_skipped",number=number,reason=reason)),file=sys.stderr,flush=True)
        entries,elapsed = compile_plan(sequence,material,inserts,start,missed)
    elif block is None:
        start = (datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat(timespec="seconds")
    else:
        entries,elapsed = with_set(block, catalog, sequence)
        start = block["starts_at"]
        if utc_ms(start) <= time.time()*1000:
            raise ValueError("set start elapsed during import")
    station = os.environ.get("MXT_STATION","local")
    plan = dict(schema_version="0.1",station_id=station,revision=int(time.time()*1000),
                starts_at=start,
                entries=[])
    if block is None and inserts is None:
        entries,elapsed = rotation_plan(sequence, plan, nas_rotation)
    plan["entries"] = entries
    if inserts is not None:
        durations = {v["sha256"]:v["out_ms"] for v in catalog.values()}
        durations.update({v["sha256"]:v["out_ms"] for v in material.values()})
        timeline(plan,station,durations.__getitem__)
    body = encode(plan)
    if len(body)>4*1024*1024:
        raise ValueError("plan exceeds 4 MiB, use longer tracks or shorter metadata")
    fetch("PUT",f"/v1/stations/{station}/plans/latest",body,"admin")
    print(len(entries),"entries,",round(elapsed/3600000,2),"hours")
    return plan


if __name__=="__main__":
    if sys.argv[1:2]==["--keys"]:
        keys(sys.argv[2])
    else:
        import argparse
        cli = argparse.ArgumentParser()
        cli.add_argument("folder",type=Path)
        mode = cli.add_mutually_exclusive_group()
        mode.add_argument("--set",dest="block",type=Path)
        mode.add_argument("--inserts",type=Path)
        args = cli.parse_args()
        if args.block and args.block.stat().st_size > 131072:
            cli.error("set exceeds 128 KiB")
        block = json.loads(args.block.read_bytes()) if args.block else None
        if args.block and not isinstance(block,dict):
            cli.error("invalid set")
        if args.inserts and args.inserts.stat().st_size>131072:
            cli.error("inserts exceed 128 KiB")
        inserts = json.loads(args.inserts.read_bytes()) if args.inserts else None
        if args.inserts and not isinstance(inserts,dict):
            cli.error("invalid inserts")
        publish(args.folder.resolve(), block=block, inserts=inserts)
