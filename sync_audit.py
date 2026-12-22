"""Offline comparison of the current mix plan and the Studio sync preview."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import statistics
import subprocess

from mix_audit import phase_at
import rolling
import smartmix
from stream_probe import decoder


def candidates(tracks, cache, pairs, limit, skip=0):
    used = Counter()
    for index, (a, b) in enumerate(zip(tracks, tracks[1:]), 1):
        x, y = cache.get(a["id"]), cache.get(b["id"])
        p = pairs.get(smartmix.media(a))
        if not x or not y or not p or not p.get("beats") or p.get("next") != smartmix.media(b):
            continue
        delta = y["bpm"] - x["bpm"]
        if not delta or used[delta > 0] >= limit+skip:
            continue
        if not all(re.fullmatch("[a-f0-9]{1,24}", t["id"]) for t in (a,b)):
            continue
        used[delta > 0] += 1
        if used[delta > 0] <= skip:
            continue
        yield index, a, b, x, y, p


def offsets(left, right, a, b, out, start, fade):
    result = []
    for time in (0, fade/2, fade):
        pa = phase_at(left, a, out+time)
        pb = phase_at(right, b, start+time)
        result.append(None if pa is None or pb is None else round(1000*math.remainder(pb-pa, 120/(a+b))))
    return result


def compare(row, p, x, y):
    a, b = x["bpm"], y["bpm"]
    before = offsets(row["a"], row["b"], a, b, p["end"]-p["fade"]-row["skip"], p["start"], p["fade"])
    after = offsets(row["a"], row["render"], a, a, row["out"]-row["skip"], 0, row["fade"])
    return dict(before_ms=before, after_ms=after, local=row["local"], estimated=row["estimated"])


def assess(row):
    """Screen for listening only. Bass pulse alignment cannot certify the downbeat."""
    if "after_ms" not in row or None in row["before_ms"]+row["after_ms"]:
        return "uncertain"
    before, after = (max(map(abs, row[k])) for k in ("before_ms","after_ms"))
    if before > 60:
        return "check_grid"
    if after > 60 or after > before:
        return "check_sync"
    return "listen"


def summary(rows):
    valid = [r for r in rows if "after_ms" in r and None not in r["before_ms"]+r["after_ms"]]
    result = dict(total=len(rows), comparable=len(valid), uncertain=len(rows)-len(valid),
                  screening=Counter(assess(r) for r in rows))
    if valid:
        before, after = [[max(map(abs, r[key])) for r in valid] for key in ("before_ms","after_ms")]
        result.update(median_peak_before_ms=statistics.median(before), median_peak_after_ms=statistics.median(after),
                      improved=sum(b<a for a,b in zip(before,after)), worse=sum(b>a for a,b in zip(before,after)),
                      over_60_ms=sum(v>60 for v in after))
    return result


def audit(limit, skip=0):
    plan = rolling.load()
    folder = Path(plan["folder"]).resolve()
    if folder.parent != rolling.STATE.parent.resolve() or not folder.name.startswith("radio-"):
        raise ValueError("Unbekannter Radiopuffer")
    cache = json.loads(smartmix.CACHE.read_text())
    pairs = json.loads((folder/"mix.json").read_text())
    ffmpeg = decoder()
    if not ffmpeg:
        raise ValueError("FFmpeg fehlt")
    rows = []
    for index, a, b, x, y, p in candidates(plan["tracks"],cache,pairs,limit,skip):
        entry = dict(position=index, bpm=[x["bpm"], y["bpm"]])
        rows.append(entry)
        job = dict(files=[str(folder/(t["id"]+".mp3")) for t in (a,b)],
                   bounds=dict(length=a["ms"]/1000, second=b["ms"]/1000, limit=smartmix.outro_limit(a,x)),
                   analysis=[x,y], pair=p)
        try:
            reply = subprocess.run(["node",str(Path(__file__).with_suffix(".cjs")),ffmpeg],
                input=json.dumps(job).encode(), capture_output=True, check=True, timeout=60)
            row = json.loads(reply.stdout)
            entry.update(dict(error=row["error"]) if "error" in row else compare(row,p,x,y))
        except FileNotFoundError:
            raise SystemExit("Node.js fehlt")
        except (ValueError, subprocess.SubprocessError):
            entry.update(error="Audio oder Studio-Renderer nicht auswertbar")
    for row in rows:
        row["screening"] = assess(row)
    return dict(summary=summary(rows), samples=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-direction",type=int,default=4)
    parser.add_argument("--skip-per-direction",type=int,default=0)
    args = parser.parse_args()
    if not 1 <= args.per_direction <= 50 or args.skip_per_direction < 0:
        parser.error("1 bis 50 Paare je Richtung, nur nichtnegative Anzahl überspringen")
    print(json.dumps(audit(args.per_direction,args.skip_per_direction), ensure_ascii=True))
