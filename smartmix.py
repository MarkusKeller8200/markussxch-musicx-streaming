"""Beat and energy estimates for copied MP3s. No ID3 writes."""
import json
import math
import re
from pathlib import Path
import studio_grid
import struct
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor

import rolling

CACHE = rolling.STATE.with_name("grids-v2.json")
progress = {"message":"Analyse ausstehend"}
guard = threading.Lock()


def envelope(path, *, decoder=None, diagnostics=None):
    # Stereo proxy: left = bass, right = original mono. 10 ms windows.
    from stream_probe import decoder as resolve_decoder
    exe = decoder or resolve_decoder()
    if not exe:
        raise OSError("FFmpeg fehlt")
    filters = ("[0:a:0]aresample=4000,aformat=channel_layouts=mono,asplit=2[a][b];"
               "[a]lowpass=f=145,highpass=f=38,pan=mono|c0=c0[l];"
               "[l][b]join=inputs=2:channel_layout=stereo:map=0.0-FL|1.0-FR[out]")
    options = ["-filter_complex_threads","1","-f","mp3"] if decoder else []
    result = subprocess.run([exe,"-nostdin","-v","error","-threads","1","-protocol_whitelist","file",*options,
                             "-i",str(path),"-filter_complex",filters,"-map","[out]","-t","1804" if diagnostics is not None else "1800",
                             "-f","s16le","-"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                            check=diagnostics is None,timeout=45,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0) |
                            (getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0) if decoder else 0))
    raw = result.stdout
    if diagnostics is not None:
        # Only expose categories. FFmpeg messages can contain local paths.
        messages = result.stderr.lower().splitlines()
        artwork = (b"[png @", b"[mjpeg @", b"[webp @", b"[bmp @", b"[gif @")
        errors = [line for line in messages if line.strip() and not line.lstrip().startswith(artwork)]
        if any(line.lstrip().startswith(artwork) for line in messages):
            diagnostics.append("cover")
        error = b"\n".join(errors)
        if result.returncode and not raw and not any(token in error for token in
                (b"invalid data",b"header missing",b"failed to read frame",b"invalid frame",b"error decoding")):
            result.check_returncode()
        if error or result.returncode:
            diagnostics.append("header" if b"header missing" in error else "decoder")
    bass, level = [], []
    for block in struct.iter_unpack("<80h", raw[:len(raw)//160*160]):
        bass.append(sum(map(abs,block[::2])))
        level.append(sum(map(abs,block[1::2])))
    return bass,level


def pulse(bass, bpm, offset):
    period = 6000 / bpm
    bins = round(period)
    hist = [0.] * bins
    for i in range(3,len(bass)):
        rise = max(0,bass[i]-bass[i-3])
        hist[round((offset+i)/period*bins)%bins] += rise
    mass = sum(hist)
    if not mass:
        return 0.,0.
    peaks = [sum(hist[(i+j)%bins] for j in range(-2,3)) for i in range(bins)]
    idx = peaks.index(max(peaks))
    return (idx*period/bins-2)%period/100, round(peaks[idx]/mass,3)


def structure(level):
    power = [sum(level[i:i+100])/100 for i in range(0,len(level)-99,100)]
    if len(power)<30 or not max(power):
        raise ValueError("Kein Signal")
    ref = sorted(power)[int(.75*len(power))]
    if ref <= 0:
        raise ValueError("Zu wenig Signal")
    active = [i for i,v in enumerate(power) if v > .12*ref]
    strong = [i for i,v in enumerate(power) if v > .70*ref]
    breaks = []
    start = None
    for i in range(strong[0],strong[-1]+1):
        if power[i] < .45*ref:
            if start is None:
                start=i
        elif start is not None:
            if i-start >= 4:
                breaks.append([start,i])
            start=None
    return dict(intro=strong[0],outro=strong[-1]+1,breaks=breaks,
                sound=active[0],tail=active[-1]+1)


def analyse(path, track):
    from audio_analysis import analyse_signal
    bass,level = envelope(path)
    info = structure(level)
    grid = track.get("grid")
    bpm = grid["bpm"] if grid else track["bpm"]
    if not 65 <= bpm <= 200 or abs(len(level)*10-track["ms"])>3000:
        raise ValueError("Unzuverlässige Zeitbasis")
    if not grid:
        estimate = analyse_signal(bass,level,bpm,info)
        measured = library_info(track,estimate)
        if measured:
            return verify_grid(path,track,measured)
    info.update(seconds=len(level)/100,bpm=bpm,source=grid["source"] if grid else "Audio")
    for edge in ("in","out"):
        pos = info["sound"]*100 if edge=="in" else max(0,info["tail"]*100-2400)
        phase,quality = pulse(bass[pos:pos+2400],bpm,pos)
        if grid and abs((phase-grid["first"]+30/bpm)%(60/bpm)-30/bpm)<.06:
            phase = grid["first"]%(60/bpm)
        info[edge] = dict(phase=phase,quality=quality)
    return verify_grid(path,track,info)


def library_info(track, estimate):
    """Only reuse matching, stable measurements. Keep explicit grids authoritative."""
    if not estimate or track.get("grid") or not (estimate.get("grid") or {}).get("stable"):
        return None
    if (abs(estimate["seconds"]*1000-track["ms"])>1000 or
            (track["bpm"] and abs(estimate["bpm"]-track["bpm"])>=.01)):
        return None
    info = dict(estimate["structure"],seconds=estimate["seconds"],bpm=estimate["bpm"],
                source="MusiCX Audio",downbeat=estimate["downbeat"],phrase=estimate.get("phrase"))
    for i,(edge,key) in enumerate((("in","first"),("out","last"))):
        info[edge] = dict(phase=estimate["grid"][key],quality=estimate["strength"][i])
    return info


def apply_library(tracks, stamp, cache, database):
    import audio_analysis
    import sqlite3
    rows = [{} for _ in tracks]
    try:
        audio_analysis.attach(database,[dict(t,stamp=stamp.get(t["id"])) for t in tracks],rows)
        updates = {}
        for t,row in zip(tracks,rows):
            uid = t["id"]
            if cache.get(uid,{}).get("studio"):
                continue
            info = library_info(t,row.get("analysis"))
            if info:
                updates[uid] = dict(info,size=t["size"],stamp=stamp[uid])
                old = cache.get(uid,{})
                if old.get("size")==t["size"] and old.get("stamp")==stamp[uid] and "vocals" in old:
                    updates[uid]["vocals"] = old["vocals"]
        cache.update(updates)
    except (sqlite3.Error,OSError,ValueError,TypeError,KeyError,IndexError,AttributeError):
        # An unavailable optional library must not stop the radio.
        return


def verify_grid(path,t,info):
    result = dict(info)
    tag = t.get("grid") or studio_grid.lookup(path)
    if not tag or tag.get("conf",1)<.60 or abs(tag["bpm"]-t["bpm"])>1:
        return result
    result["studio"] = tag
    period = 60/tag["bpm"]
    # Keep the locally measured phase when the global grid has drifted.
    good = []
    for edge, anchor in (("in",info["sound"]+12),("out",info["tail"]-12)):
        local = info[edge]["phase"]
        beat = local + round((anchor-local)*info["bpm"]/60)*60/info["bpm"]
        good.append(abs((beat-tag["first"]+period/2)%period-period/2)<=.045)
    if all(good):
        result.pop("downbeat",None)
        result.pop("phrase",None)
        for edge in ("in","out"):
            result[edge] = dict(info[edge],phase=tag["first"]%period)
        result.update(source=tag["source"],bpm=tag["bpm"])
    return result


def transition(a,b,x,y):
    return decision(a,b,x,y)[0]


def outro_limit(a,x):
    length = a.get("ms",0)/1000
    cue = (a.get("outro_ms") or 0)/1000
    if 12 <= cue < length:
        return cue
    if not x or abs(x["seconds"]-length) > 1:
        return None
    if max(12,length*2/3) <= x["outro"] <= length:
        return x["outro"]
    return None


def planned(a,b,x,y):
    pair, reason = decision(a,b,x,y)
    if pair:
        return pair
    limit = outro_limit(a,x)
    if limit is None or limit+4 >= a["ms"]/1000:
        return None
    return dict(start=0,end=limit+4,fade=4,startFade=4,beats=0,
                reason=reason+" · Standardblende ab Outro")


def cue_window(track, low, high):
    """Prefer protected marks, including all legacy marks without labels."""
    marks = [v for v in track["cues"] if low <= v/1000 <= high]
    energy = track.get("energy_cues") or []
    fixed = [v for v in marks if v not in energy]
    return [v/1000 for v in (fixed or marks)], bool(fixed)


def decision(a,b,x,y):
    if not x or not y:
        return None, "Audioanalyse fehlt"
    if min(x["out"]["quality"],y["in"]["quality"]) < .26:
        return None, "Beat am Mixpunkt unsicher"
    pa,pb = 60/x["bpm"],60/y["bpm"]
    # Bound the phase error at both ends, with exact alignment at the centre.
    beats = next((n for n in (32,16,8) if n*abs(pa-pb) <= .105
                  and 3 <= n*pa <= 16 and n*pa < min(x["seconds"],y["seconds"])/3
                  and (n<=8 or x["seconds"]-x["outro"]+y["intro"]>=n*pa*.6)),0)
    if not beats:
        return None, "Keine passende Blendenlänge für Tempo und Struktur"
    duration = beats*pa
    end_phase = x["out"]["phase"]
    start_phase = y["in"]["phase"]
    def snap(t,phase,period):
        return phase + period*round((t-phase)/period)
    limit = x["seconds"]
    ends, fixed_end = cue_window(a,max(limit-6,x["outro"]),limit)
    starts, fixed_start = cue_window(b,0,min(6,y["intro"]))
    protected = fixed_end or fixed_start
    end = snap(max(ends,default=min(limit,x["tail"]+.25)),end_phase,pa)
    if end>limit:
        end-=pa
    start = snap(min(starts,default=max(0,y["sound"]-.25)),start_phase,pb)+beats*(pb-pa)/2
    if start<0:
        start+=pb
    latest = outro_limit(a,x)
    capped = latest is not None and end-duration > latest
    if capped:
        end -= math.ceil((end-duration-latest)/pa)*pa
    # Keep the original beat-only plan if either bar origin is uncertain.
    aligned = False
    phrase_bars = None
    if x.get("downbeat") and y.get("downbeat"):
        origin_a, origin_b = x["downbeat"]["last"], y["downbeat"]["first"]
        out = origin_a + 4*pa*math.floor((end-duration-origin_a+1e-6)/(4*pa))
        offset = beats*(pb-pa)/2
        entry = snap(start-offset,origin_b,4*pb)+offset
        if entry < 0:
            entry += 4*pb
        def safe(out,entry):
            return (12 <= out and 0 <= entry <= 8
                    and entry+duration <= y["seconds"]-12 and (limit-out-duration<=8 or capped)
                    and not any(r>out and l<out+duration for l,r in x["breaks"])
                    and not any(r>entry and l<entry+duration for l,r in y["breaks"]))
        if x.get("phrase") and y.get("phrase") and not protected:
            # Never cut a long outro or skip the opening to chase a distant phrase.
            xa,yb = x["phrase"],y["phrase"]
            span = 4*pa*xa["bars"]
            boundary = xa["last"]+span*math.floor((out-xa["last"]+1e-6)/span)
            opening = yb["first"]+offset
            if (0 <= out-boundary+1e-6 <= 8*pa+.00001 and abs(opening-entry)<=8*pb+.00001
                    and safe(boundary,opening)):
                out,entry = boundary,opening
                phrase_bars = [xa["bars"],yb["bars"]]
        if safe(out,entry):
            end,start,aligned = out+duration,entry,True
    if ((limit-end>8 and not capped)
        or start>8 or end-duration<12 or start+duration>y["seconds"]-12):
        return None, "Mixpunkt ausserhalb des sicheren Zeitfensters"
    if any(r>end-duration and l<end for l,r in x["breaks"]):
        return None, "Break im auslaufenden Titel"
    if any(r>start and l<start+duration for l,r in y["breaks"]):
        return None, "Break im Folgetitel"
    exit_time = round(end,5)
    if latest is not None:
        exit_time = min(exit_time,round(latest+round(duration,5),5))
    return dict(start=round(start,5),end=exit_time,fade=round(duration,5),
                startFade=round(duration,5),beats=beats,drift=round(500*beats*abs(pa-pb)),
                cue=protected,energyCue=bool(ends or starts) and not protected,
                barEstimated=aligned,phraseBars=phrase_bars), None


def media(t):
    return "/music/"+t["id"]+".mp3"


def plan_pairs(tracks,cache):
    pairs = {}
    for a,b in zip(tracks,tracks[1:]):
        pair = planned(a,b,cache.get(a["id"]),cache.get(b["id"]))
        if pair:
            pairs[media(a)] = dict(pair,next=media(b))
    return pairs


def update(state,cache):
    tracks = state["tracks"]
    folder = Path(state["folder"])
    pairs = plan_pairs(tracks,cache)
    rolling.atomic(folder/"mix.json",json.dumps(pairs))
    rolling.atomic(CACHE,json.dumps(cache))
    adaptive = sum(bool(p.get("beats")) for p in pairs.values())
    progress.update(message=f"{adaptive} adaptive Übergänge · {len(tracks)-1-adaptive} Standardblenden")
    return pairs


def probe_timing(plan, fade):
    """Allow only the bounded renderer clock, never the complete channel plan."""
    if not isinstance(plan, dict):
        return None
    a, b = plan.get("barTimes"), plan.get("sourceBars")
    if not (isinstance(a, list) and isinstance(b, list) and 2 <= len(a) == len(b) <= 17):
        return None
    point, ramp, tail = (plan.get(k) for k in ("point", "returnSeconds", "tail"))
    if not all(type(v) in (int, float) and 0 <= v <= 60 for v in (*a, *b, fade, point, ramp, tail)):
        return None
    if not (a[0] == b[0] == 0 and 0 < point < fade <= 16.001 and abs(a[-1]-fade) < .0001
            and 0 < ramp <= tail <= 40):
        return None
    for i in range(1, len(a)):
        dt, source = a[i]-a[i-1], b[i]-b[i-1]
        if not (1 <= dt <= 5 and .75 <= source/dt <= 1.25):
            return None
    return dict(barTimes=a, sourceBars=b, point=point, returnSeconds=ramp, tail=tail)


def probe_phase(plan):
    """Renderer estimates after stretching and before EQ, independent of stream onset."""
    if not isinstance(plan, dict):
        return None
    points = plan.get("measured")
    if not (isinstance(points, list) and len(points) == 5 and
            all(v is None or (type(v) is int and -500 <= v <= 500) for v in points)):
        return None
    result = dict(measured=points)
    bpm = plan.get("bpm")
    if (isinstance(bpm, list) and len(bpm) == 2 and
            all(type(v) in (int, float) and 0 < v <= 400 for v in bpm)):
        result["bpm"] = bpm
    return result


def recent_probe_plans():
    """Read a bounded tail only when the history view needs a legacy clock."""
    path = rolling.STATE.with_name("test-channel.jsonl")
    plans = {}
    try:
        if path.is_symlink() or not path.is_file():
            return plans
        with path.open("rb") as log:
            log.seek(max(0, path.stat().st_size-1048576))
            for line in log.read(1048576).splitlines():
                if b'"plan"' not in line or len(line)>32768:
                    continue
                try:
                    plan = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                if isinstance(plan, dict) and plan.get("event") == "plan" and type(plan.get("stamp")) is str:
                    plans[plan["stamp"]] = plan
    except OSError:
        pass
    return plans


def probe_history(*, recover=True):
    """Only expose timing, never local paths or track metadata."""
    try:
        paths = sorted(rolling.STATE.parent.glob("mix-probe-*.jsonl"), reverse=True)
        path = next((p for p in paths if not p.is_symlink() and p.is_file()), None)
        if not path or not 0 < path.stat().st_size <= 1048576:
            return []
        with path.open("rb") as f:
            lines = f.read(1048576).splitlines()[-101:]
        history = []
        plans = None
        for line in reversed(lines):
            try:
                row = json.loads(line)
                n, ms = row["number"], row["deck_b_ms"]
                if type(n) is int and 0 < n < 10**9:
                    ok = row["reliable"] is True and type(ms) in (float, int) and math.isfinite(ms)
                    result = dict(number=n, reliable=ok, deck_b_ms=ms if ok else None)
                    levels = row.get("streamDbfs")
                    if (ok and abs(ms)<=60 and isinstance(levels,list) and len(levels)==3 and
                            all(type(v) in (int,float) and -91<=v<=0 for v in levels)):
                        result["streamDbfs"] = levels
                    if row.get("mode") in ("swap", "blend", "none"):
                        result["mode"] = row["mode"]
                    if type(row.get("bpm")) in (float, int) and 0 < row["bpm"] <= 400:
                        result["bpm"] = row["bpm"]
                    if type(row.get("beats")) is int and 0 < row["beats"] <= 1024:
                        result["beats"] = row["beats"]
                    if type(row.get("target")) is int and n <= row["target"] <= 100:
                        result["target"] = row["target"]
                    if row.get("resumed_from"):
                        result["resumed"] = True
                    key = row.get("transition")
                    if (isinstance(key, list) and len(key)==5
                            and all(isinstance(v,str) and re.fullmatch("[a-f0-9]{1,24}",v) for v in key[:2])
                            and all(type(v) in (int,float) and 0<=v<=86400 for v in key[2:])):
                        result["transition"] = key
                        stamp = row.get("plan_stamp")
                        if type(stamp) is str and re.fullmatch("[0-9]{1,24}", stamp):
                            result["plan_stamp"] = stamp
                        if result.get("mode") in ("swap", "blend"):
                            timing = probe_timing(row.get("timing"), key[4])
                            phase = probe_phase(row.get("beatPhase"))
                            if (recover and ("timing" not in row or "beatPhase" not in row) and row.get("engine") == "adaptive"
                                    and type(stamp) is str and re.fullmatch("[0-9]{1,24}", stamp)):
                                if plans is None:
                                    plans = recent_probe_plans()
                                plan = plans.get(stamp)
                                if (plan and plan.get("ids") == key[:2] and plan.get("mode") == result["mode"]
                                        and [plan.get(k) for k in ("end", "start", "fade")] == key[2:]):
                                    if "timing" not in row:
                                        timing = probe_timing(plan, key[4])
                                    if "beatPhase" not in row:
                                        phase = probe_phase(plan)
                            if timing:
                                result["timing"] = timing
                            if phase:
                                result["beatPhase"] = phase
                    history.append(result)
                    if len(history) == 100:
                        break
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
                continue
        return history[::-1]
    except (OSError, ValueError):
        return []


def last_probe():
    history = probe_history(recover=False)
    return history[-1] if history else None


def metrics(plan, index):
    tracks = plan["tracks"]
    folder = Path(plan["folder"])
    try:
        pairs = json.loads((folder/"mix.json").read_text())
        cache = json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}, rolling.duration(tracks[index+1:])
    total = 0
    for j in range(index+1,len(tracks)):
        t = tracks[j]
        prev = pairs.get(media(tracks[j-1]),{})
        start = prev.get("start",0) if prev.get("next")==media(t) else 0
        pair = pairs.get(media(t),{})
        if j+1==len(tracks) or pair.get("next")!=media(tracks[j+1]):
            pair = {}
        total += int((pair.get("end",t["ms"]/1000)-start-pair.get("fade",4))*1000)
    current = tracks[index]
    pair = pairs.get(media(current),{})
    if index+1==len(tracks) or pair.get("next")!=media(tracks[index+1]):
        pair = {}
    reason = None
    if not pair:
        reason = "Kein Folgetitel"
        if index+1 < len(tracks):
            nxt = tracks[index+1]
            _, reason = decision(current,nxt,cache.get(current["id"]),cache.get(nxt["id"]))
            reason = reason or "Kein bestätigter Mix für dieses Titelpaar"
    adaptive = sum(bool(p.get("beats")) for p in pairs.values())
    return dict(pair=pair,reason=pair.get("reason",reason),analysis=cache.get(current["id"]),adaptive=adaptive,
                nextAnalysis=cache.get(tracks[index+1]["id"]) if index+1<len(tracks) else None,
                probe=last_probe(), message=progress["message"]), total


def bootstrap():
    if not rolling.STATE.exists():
        rolling.prepare()
    state = rolling.load()
    folder = Path(state["folder"])
    if not folder.is_dir() or folder.resolve().parent != rolling.STATE.parent.resolve() or not folder.name.startswith("radio-"):
        raise ValueError("Radiopuffer neu erstellen")
    rolling.refill(state["tracks"][0]["id"], smart=True)
    print("Analysiere lokale Titel …", flush=True)
    pairs = run()
    print(progress["message"],flush=True)
    if not pairs:
        raise ValueError("Keine Übergänge analysiert. FFmpeg prüfen.")
    return folder


def run():
    with guard:
        state=rolling.load()
        folder=Path(state["folder"])
        cache=json.loads(CACHE.read_text()) if CACHE.exists() else {}
        stamp={t["id"]:t["stamp"] for t in json.loads(rolling.TIMINGS.read_text())}
        cache={k:v for k,v in cache.items() if k in stamp and v.get("stamp")==stamp[k]}
        import mp3_import
        apply_library(state["tracks"],stamp,cache,mp3_import.QUALITY)
        import vocal_marks
        for t in state["tracks"]:
            item = cache.get(t["id"])
            if item and "vocals" not in item and re.fullmatch("[a-f0-9]{1,24}",t["id"]):
                item["vocals"] = vocal_marks.read(folder/(t["id"]+".mp3"),t["ms"])
        pending=[t for t in state["tracks"] if cache.get(t["id"],{}).get("size") != t["size"]]
        for t in pending:
            cache.pop(t["id"],None)
        def scan(t):
            try:
                path = folder/(t["id"]+".mp3")
                return dict(analyse(path,t),vocals=vocal_marks.read(path,t["ms"]))
            except (OSError,ValueError,subprocess.SubprocessError):
                return None
        with ThreadPoolExecutor(3) as workers:
            for i,result in enumerate(workers.map(scan,pending)):
                if result:
                    cache[pending[i]["id"]]=dict(result,size=pending[i]["size"],stamp=stamp[pending[i]["id"]])
                if i%25==4:
                    update(state,cache)
                progress.update(message=f"Beatgrid · {i+1} / {len(pending)}")
        return update(rolling.load(),cache)


if __name__=="__main__":
    run()
    print(progress["message"])
