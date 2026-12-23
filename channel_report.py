"""Aggregate completed test mixes and sampled process load on separate clocks."""
import json
import math
import statistics
import time
from collections import Counter


def records(path, since):
    # Read from the tail so a long-running pilot need not scan the full archive.
    if not path.exists():
        return
    with path.open("rb") as f:
        pos = f.seek(0, 2)
        tail = b""
        while pos:
            size = min(pos, 65536)
            pos -= size
            f.seek(pos)
            lines = (f.read(size)+tail).split(b"\n")
            tail = lines.pop(0) if pos else b""
            for line in reversed(lines):
                try:
                    row = json.loads(line)
                    if not isinstance(row,dict) or not valid(row.get("time")):
                        continue
                    if row["time"] < since:
                        return
                    yield row
                except (ValueError,UnicodeError):
                    continue


def valid(value):
    return type(value) in (int,float) and math.isfinite(value)


def report(path, hours=48, now=None):
    now = time.time() if now is None else now
    since = now-hours*3600
    plans, played, votes, loads = {}, {}, {}, []
    errors = 0
    # A plan can be prepared before the left edge of the selected window.
    for row in records(path,since-86400):
        stamp,kind,t = row.get("stamp"),row.get("event"),row["time"]
        if t>now:
            continue
        if kind=="plan" and isinstance(stamp,str):
            plans[stamp]=row
        elif t>=since:
            if kind=="error":
                errors+=1
            elif kind=="load" and all(valid(row.get(k)) for k in ("core","maxCore","duration")):
                loads.append(row)
            elif isinstance(stamp,str):
                if kind=="played":
                    played.setdefault(stamp,t)
                elif kind=="vote":
                    votes.setdefault(stamp,row.get("value"))

    mixes, peaks, cpu, memory = [], [], [], []
    modes = Counter()
    failures = fallback = partial = 0
    for stamp,t in played.items():
        plan = plans.get(stamp)
        if not plan or plan.get("mode") not in ("swap","blend","none") or not isinstance(plan.get("titles"),list):
            continue
        mode = plan["mode"]
        modes[mode]+=1
        values = [abs(x) for x in (plan.get("measured") or []) if valid(x)]
        if len(values)==5:
            peaks.append(max(values))
        elif values:
            partial+=1
        reason = plan.get("reason","")
        failed = plan.get("failed",reason in ("Analyse oder Rendering fehlgeschlagen","Ersatzblende nach Fehler"))
        failures+=bool(failed)
        fallback+=mode=="none" and plan.get("policy") in ("adaptive","prefer")
        if valid(plan.get("cpuSeconds")):
            cpu.append(plan["cpuSeconds"])
        if valid(plan.get("peakMiB")):
            memory.append(plan["peakMiB"])
        mixes.append(dict(time=t,titles=plan["titles"],mode=mode,reason=reason,
                          ms=max(values,default=None),points=len(values),vote=votes.get(stamp),
                          cpu=plan.get("cpuSeconds"),failed=failed))
    buckets = [None]*min(hours,48)
    covered = total = 0
    for row in loads:
        if valid(row.get("peakMiB")):
            memory.append(row["peakMiB"])
        i = min(len(buckets)-1,int((row["time"]-since)*len(buckets)/(hours*3600)))
        peak = row["maxCore"]
        buckets[i]=max(buckets[i] or 0,peak)
        duration = min(row["duration"],row["time"]-since)
        covered+=duration
        total+=duration*row["core"]
    return dict(hours=hours,until=now,completed=len(mixes),unmatched=len(played)-len(mixes),modes=modes,
                full=len(peaks),partial=partial,median=statistics.median(peaks) if peaks else None,
                peak=max(peaks,default=None),over40=sum(v>40 for v in peaks),
                failures=failures,fallback=fallback,errors=errors,
                cpuSeconds=round(statistics.mean(cpu),2) if cpu else None,
                peakMiB=max(memory,default=None),covered=int(covered),buckets=buckets,
                meanCore=round(total/covered,2) if covered else None,
                maxCore=max((v for v in buckets if v is not None),default=None),
                recent=mixes[:20])
