"""Recalculate a 4/4 candidate plan. Never write the running rotation."""
import argparse
import hashlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import re
import subprocess

import rolling
import smartmix
from stream_probe import decoder


def grid(info, edge):
    # TagStudio first is a beat reference, not a verified musical downbeat.
    tag = info.get("studio")
    local = info[edge]
    if not tag and info.get("downbeat") and local["quality"] >= .26:
        return info["downbeat"]["first" if edge=="in" else "last"], 60/info["bpm"]
    if (not tag or tag.get("conf", 1) < .60 or local["quality"] < .26
            or abs(tag["bpm"]-info["bpm"]) >= .01):
        return None
    period = 60 / info["bpm"]
    beat = round((tag["first"]-local["phase"])/period)
    origin = local["phase"] + beat*period
    if abs(origin-tag["first"]) >= .045:
        return None
    return origin, period


def confirmations(path, folder):
    """Match exported browser choices to the exact MP3 and both analysis edges."""
    if path.stat().st_size > 4_000_000:
        raise ValueError("Bestätigungsdatei zu gross")
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("records"), list):
        raise ValueError("Unbekanntes Format der Bestätigungen")
    saved, hashes = {}, {}
    for item in data["records"]:
        if not isinstance(item, dict) or not re.fullmatch("[0-9a-f]{64}", str(item.get("sha"))) or item["sha"] in saved:
            raise ValueError("Ungültige oder doppelte Bestätigung")
        if type(item.get("shift")) is not int or not 0 <= item["shift"] <= 3:
            raise ValueError("Unbekannte Taktposition")
        saved[item["sha"]] = item

    def resolve(track, info, position):
        identity = track["id"]
        if not re.fullmatch("[a-f0-9]{24}", identity):
            return None
        if identity not in hashes:
            try:
                with (folder / (identity+".mp3")).open("rb") as stream:
                    h = hashlib.sha256()
                    for block in iter(lambda: stream.read(1024*1024), b""):
                        h.update(block)
                    hashes[identity] = h.hexdigest()
            except OSError:
                return None
        item = saved.get(hashes[identity])
        if not item:
            return None
        tag, beat = info.get("studio") or {}, info.get("downbeat") or {}
        profile = [info["bpm"], info["in"]["phase"], info["in"]["quality"],
                   info["out"]["phase"], info["out"]["quality"], tag.get("bpm"),
                   tag.get("first"), tag.get("conf"), beat.get("first"), beat.get("last")]
        origin, period = position
        if (profile != item.get("profile") or item.get("bpm") != info["bpm"]
                or type(item.get("origin")) not in (int, float) or not abs(item["origin"]) < 86400):
            return None
        beats = (item["origin"]-origin)/period
        if abs(beats-round(beats))*period > .045:
            return None
        return (item["shift"]+round(beats)) % 4
    return resolve


def propose(a, b, x, y, previous, accents=None, confirmed=None):
    row = {"a":a["id"], "b":b["id"], "old_offset_beats":None}
    if not x or not y:
        return dict(row, status="missing_analysis")
    ga, gb = grid(x,"out"), grid(y,"in")
    if not ga or not gb:
        return dict(row, status="uncertain_grid")
    first_a, pa = ga
    first_b, pb = gb
    if previous and previous.get("beats"):
        old_a = (previous["end"]-previous["fade"]-first_a)/pa
        old_b = (previous["start"]-first_b)/pb
        if max(abs(old_a-round(old_a))*pa, abs(old_b-round(old_b))*pb) <= .060:
            row["old_offset_beats"] = (round(old_b)-round(old_a)) % 4
    pair, reason = smartmix.decision(a,b,x,y)
    if not pair:
        return dict(row,status="fallback",reason=reason)
    manual = [confirmed(a,x,ga),confirmed(b,y,gb)] if confirmed else [None,None]
    for i, info in enumerate((x, y)):
        shift = (info.get("studio") or {}).get("confirmed_shift")
        if manual[i] is None and type(shift) is int and 0 <= shift <= 3:
            manual[i] = shift
    if confirmed or any(n is not None for n in manual):
        row["confirmed_offsets"] = manual
    if accents and None in manual:
        shifts = accents(a,b,x,y,pair)
        if shifts is None:
            return dict(row,status="audio_unavailable")
        row["estimated_offsets"] = shifts
        shifts = [n if n is not None else guess for n,guess in zip(manual,shifts)]
        if None in shifts:
            return dict(row,status="ambiguous_downbeat")
    else:
        shifts = [n or 0 for n in manual]
    first_a += shifts[0]*pa
    first_b += shifts[1]*pb
    beats = pair["beats"]
    duration = beats*pa
    limit = min(a["ms"]/1000, x["seconds"])
    latest = min(pair["end"]-duration, limit-duration)
    outro = smartmix.outro_limit(a,x)
    if outro is not None:
        latest = min(latest,outro)
    out = first_a + 4*pa*math.floor((latest-first_a+1e-5)/(4*pa))
    if out > latest+1e-5:
        return dict(row,status="outside_window")
    # B will consume beats*pb source seconds while playing for beats*pa.
    # Remove the old centre-of-fade compensation before choosing the bar.
    cue = pair["start"]-beats*(pb-pa)/2
    start = first_b+4*pb*max(math.ceil(-first_b/(4*pb)),math.floor((cue-first_b)/(4*pb)+.5))
    end_b = start+beats*pb
    if (out<12 or start<0 or start>8 or end_b+32*pb+2>min(b["ms"]/1000,y["seconds"])
            or out+duration>limit+1e-5):
        return dict(row,status="outside_window")
    if (any(r>out and l<out+duration for l,r in x["breaks"])
            or any(r>start and l<end_b for l,r in y["breaks"])):
        return dict(row,status="break")
    return dict(row,status="review",out_a=round(out,5),start_b=round(start,5),
                bars=beats//4,fade_s=round(duration,5),rate_b=round(pb/pa,8),
                return_bars=8,downbeat_confirmed=None not in manual)


def build(tracks,cache,pairs,accents=None,confirmed=None):
    rows = []
    counts = Counter()
    offsets = Counter()
    for a,b in zip(tracks,tracks[1:]):
        old = pairs.get(smartmix.media(a))
        if old and old.get("next") != smartmix.media(b):
            old = None
        row = propose(a,b,cache.get(a["id"]),cache.get(b["id"]),old,accents,confirmed)
        rows.append(row)
        counts[row["status"]] += 1
        if old and old.get("beats"):
            delta = row["old_offset_beats"]
            offsets[str(delta) if delta is not None else "unknown"] += 1
    return dict(preview_only=True,summary=dict(total=len(rows),status=counts,
                old_adaptive_offsets=offsets),transitions=rows)


def complete_cache(state, folder, cache):
    missing = [t for t in state["tracks"] if t["id"] not in cache]
    if not missing:
        return
    binary = decoder()
    if not binary:
        raise ValueError("FFmpeg fehlt")
    def scan(t):
        if not re.fullmatch("[a-f0-9]{1,24}",t["id"]):
            return None
        try:
            return smartmix.analyse(folder/(t["id"]+".mp3"),t)
        except (OSError,ValueError,subprocess.SubprocessError):
            return None
    original = os.environ.get("MUSICX_FFMPEG")
    os.environ["MUSICX_FFMPEG"] = binary
    try:
        with ThreadPoolExecutor(2) as pool:
            for t, info in zip(missing,pool.map(scan,missing)):
                if info:
                    cache[t["id"]] = info
    finally:
        if original is None:
            os.environ.pop("MUSICX_FFMPEG",None)
        else:
            os.environ["MUSICX_FFMPEG"] = original


def detector(folder):
    binary = decoder()
    if not binary:
        raise ValueError("FFmpeg fehlt")
    def detect(a,b,x,y,pair):
        if not all(re.fullmatch("[a-f0-9]{1,24}",t["id"]) for t in (a,b)):
            raise ValueError("Unbekannte Titel-ID")
        job = dict(files=[str(folder/(t["id"]+".mp3")) for t in (a,b)],analysis=[x,y],pair=pair)
        try:
            reply = subprocess.run(["node",str(Path(__file__).with_name("sync_audit.cjs")),binary,"--bars"],
                                   input=json.dumps(job).encode(),capture_output=True,check=True,timeout=45)
        except FileNotFoundError:
            raise SystemExit("Node.js fehlt")
        except subprocess.SubprocessError:
            if not all(Path(f).is_file() for f in job["files"]):
                return None
            raise
        return json.loads(reply.stdout)["detected"]
    return detect


def recalculate(accents=False, confirmed=None):
    state = rolling.load()
    folder = Path(state["folder"]).resolve()
    if folder.parent != rolling.STATE.parent.resolve() or not folder.name.startswith("radio-"):
        raise ValueError("Unbekannter Puffer")
    path = folder/"mix.json"
    cache = json.loads(smartmix.CACHE.read_bytes())
    complete_cache(state,folder,cache)
    state = rolling.load()
    if Path(state["folder"]).resolve()!=folder:
        raise RuntimeError("Puffer gewechselt")
    original = path.read_bytes()
    report = build(state["tracks"],cache,json.loads(original),detector(folder) if accents else None,
                   confirmations(confirmed,folder) if confirmed else None)
    latest = rolling.load()
    if latest["folder"]!=state["folder"]:
        raise RuntimeError("Puffer gewechselt")
    if latest["tracks"]!=state["tracks"] or path.read_bytes()!=original:
        if not accents:
            raise RuntimeError("Sendeplan inzwischen geändert. Erneut berechnen.")
        # A full audio pass may outlast a rolling refill. Explicitly mark the old snapshot.
        report["summary"]["snapshot_outdated"] = True
    name = "accent-plan-preview.json" if accents else "bar-plan-preview.json"
    if confirmed:
        name = "confirmed-plan-preview.json"
    rolling.atomic(rolling.STATE.with_name(name),json.dumps(report))
    return report["summary"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--accents",action="store_true")
    parser.add_argument("--confirmed",type=Path,help="Lokaler Export musicx-eins.json")
    args = parser.parse_args()
    print(json.dumps(recalculate(args.accents,args.confirmed)))
