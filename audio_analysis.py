"""Independent, local audio estimates for the library, never ID3 or live plan writes."""
from contextlib import closing
import json
import math
import sqlite3
import threading

import smartmix

worker = threading.Lock()


def estimate_bpm(bass):
    # Autocorrelate bass attacks on at most one minute of the track.
    start = max(3, (len(bass)-6000)//2)
    attacks = [max(0, bass[i]-bass[i-3]) for i in range(start, min(len(bass), start+6000))]
    energy = sum(x*x for x in attacks)
    if not energy:
        return None
    def score(lag):
        return sum(x*y for x,y in zip(attacks, attacks[lag:])) / energy
    scores = {lag:score(lag) for lag in range(29,95)}
    lag = max(range(30,93), key=scores.get)
    if scores[lag] < .22:
        return None
    # Refine the period over eight beats to reduce 10 ms rounding errors.
    long_lag = max(range(8*lag-4,8*lag+5), key=score)
    bpm = round(48000/long_lag, 2)
    return bpm if 65 <= bpm <= 200 else None


def accented_beat(bass, info, period, first, last):
    """Estimate the accented beat modulo four in two disjoint 16-bar windows."""
    start = math.ceil((info["sound"]-first)/period)
    end = math.floor((info["tail"]-last-.15)/period)+1
    if end-start < 128:
        return None

    def winner(begin, phase):
        votes = [0]*4
        for bar in range(begin,begin+64,4):
            hits = []
            for n in range(bar,bar+4):
                center = round(100*(phase+n*period))
                hits.append(max((bass[i]-bass[i-3] for i in
                                 range(max(3,center-4),min(len(bass),center+10))),default=0))
            top, second = sorted(range(4),key=hits.__getitem__,reverse=True)[:2]
            if hits[top] > 0 and hits[top] > 1.15*hits[second] and min(hits)>0:
                votes[(bar+top)%4] += 1
        best = votes.index(max(votes))
        return best if votes[best]>=10 else None

    a = winner(start,first)
    if a is None or a != winner(end-64,last):
        return None
    return dict(first=round((first+a*period)%(4*period),5),
                last=round((last+a*period)%(4*period),5),confirmed=False)


def phrase_grid(boundaries, period, first, last):
    """Require the same recurring interval and origin in both halves."""
    for bars in (8,16,32):
        span = bars*4
        origins = []
        for half in boundaries:
            if len(half)<3:
                return None
            points = set(half)
            chains = {n%span for n in half if n+span in points and n+2*span in points}
            if len(chains)!=1:
                break
            origin = next(iter(chains))
            # Off-beat accents are not competing downbeats. Require an absolute
            # majority among the remaining boundaries and no competing chain.
            votes = sum(n%4==origin%4 for n in half)
            matches = sum(n%span==origin for n in half)
            if matches*2 <= votes:
                break
            origins.append(origin)
        if len(origins)==2 and origins[0]==origins[1]:
            return dict(bars=bars,first=round((first+origin*period)%(span*period),5),
                        last=round((last+origin*period)%(span*period),5))
    return None


def section_beat(level, info, period, first, last, boundaries=None):
    """Vote on repeated changes between bars, comparing like beats one bar apart."""
    start = math.ceil((info["sound"]-first)/period)
    end = math.floor((info["tail"]-last)/period)
    count = end-start
    if count < 256:
        return None
    energy = []
    for n in range(count):
        t = first+(start+n)*period+(last-first)*n/count
        i = max(0,round(100*t))
        energy.append(math.log1p(sum(level[i:i+round(100*period)])))
    # A section boundary changes several successive beats. Isolated hits,
    # repeated kick/snare patterns and uniform level ramps have no clear peak.
    changes = [abs(a-b) for a,b in zip(energy,energy[4:])]
    scores = [sum(changes[i:i+4]) for i in range(len(changes)-3)]
    votes = [[0]*4 for _ in range(2)]
    for i in range(8,len(scores)-8):
        value = scores[i]
        if value < .65 or value < max(scores[i-8:i+9]):
            continue
        if value-max(scores[i-1],scores[i+1]) < .06*value:
            continue
        half = int(i>=len(scores)//2)
        # changes[i] compares beat i with i+4, the first beat after the boundary.
        boundary = start+i+4
        votes[half][boundary%4] += 1
        if boundaries is not None:
            boundaries[half].append(boundary)
    a,b = (v.index(max(v)) for v in votes)
    if a!=b or any(v[a]<3 or v[a]*3<sum(v)*2 for v in votes):
        return None
    return dict(first=round((first+a*period)%(4*period),5),
                last=round((last+a*period)%(4*period),5),confirmed=False)


def analyse_signal(bass, level, bpm, info=None):
    info = info or smartmix.structure(level)
    if not bpm or not 65 <= bpm <= 200:
        bpm = estimate_bpm(bass)
        source = "audio"
    else:
        source = "id3"
    result = dict(intro=info["intro"], outro=info["outro"] if info["outro"] < len(level)//100 else None,
                  bpm=bpm, tempoSource=source if bpm else None, grid=None, downbeat=None,
                  structure=info,seconds=len(level)/100)
    if not bpm:
        return result
    period = 60/bpm
    phases = []
    for pos in (info["sound"]*100, max(0, info["tail"]*100-2400)):
        window = bass[pos:pos+2400]
        phase, strength = smartmix.pulse(window, bpm, pos)
        # A single transient can otherwise score 100% in the phase histogram.
        threshold = max(window, default=0)*.08
        beats = {round((pos+i)/100/period) for i in range(3,len(window))
                 if window[i]-window[i-3] > threshold}
        phases.append((phase, strength if len(beats)>=8 else 0))
    (first, q_in), (last, q_out) = phases
    result["strength"] = [q_in,q_out]
    if min(q_in,q_out) < .26:
        return result
    delta = (last-first+period/2)%period-period/2
    result["grid"] = dict(first=round(first,5), last=round(last,5),
                          driftMs=round(delta*1000,1), stable=abs(delta)<=.045)
    if result["grid"]["stable"]:
        # Unwrap a phase crossing zero so the beat indices still match.
        accent = accented_beat(bass,info,period,first,first+delta)
        boundaries = [[],[]]
        section = section_beat(level,info,period,first,first+delta,boundaries)
        if not accent or not section or accent == section:
            result["downbeat"] = accent or section
            if result["downbeat"]:
                result["downbeat"]["method"] = "bass" if accent else "sections"
                if section:
                    phrase = phrase_grid(boundaries,period,first,first+delta)
                    if phrase and abs(math.remainder(phrase["first"]-section["first"],4*period))<.0001:
                        result["phrase"] = phrase
    # Round the energy boundaries down to a local beat. Never push an outro later.
    for name, phase in (("intro",first),("outro",last)):
        if result[name] is not None:
            result[name] = round(max(0,phase+math.floor((result[name]-phase)/period)*period),3)
    return result


def analyse(path, bpm, ms):
    from stream_probe import decoder
    exe = decoder()
    if not exe:
        raise OSError("FFmpeg")
    if not 0 < ms <= 1800000:
        raise ValueError("duration")
    issues = []
    bass, level = smartmix.envelope(path, decoder=exe, diagnostics=issues)
    cover_warning = "cover" in issues
    if cover_warning:
        issues.remove("cover")
    decoded = len(level)*10
    delta = decoded-ms
    if not decoded:
        issues.append("unreadable")
    elif abs(delta)>3000:
        issues.append("duration")
    elif not any(level):
        issues.append("silent")
    result = {}
    if not issues and decoded>=30000:
        try:
            result = analyse_signal(bass,level,bpm)
        except ValueError:
            issues.append("signal")
    # A damaged timebase must never feed an estimated beatgrid into planning.
    status = "unreadable" if not decoded else "warning" if issues else "ok"
    result["audioCheck"] = dict(status=status,issues=issues,decodedMs=decoded,deltaMs=delta)
    if cover_warning:
        result["audioCheck"]["coverWarning"] = True
    return result


def cached_object(payload):
    """A corrupt cache entry is a miss for that track only."""
    try:
        data = json.loads(payload)
        if isinstance(data,dict):
            json.dumps(data,allow_nan=False)
            return data
    except (ValueError,TypeError,RecursionError):
        pass
    return None


def valid_analysis(data):
    if not data:
        return False
    if not all(data.get(k) is None or type(data[k]) in (int,float) for k in ("intro","outro","bpm","seconds")):
        return False
    for k in ("grid","phrase","downbeat"):
        obj = data.get(k)
        if obj is not None and (not isinstance(obj,dict) or type(obj.get("first")) not in (int,float)):
            return False
    grid = data.get("grid")
    if grid is not None:
        if any(type(grid.get(k)) not in (int,float) for k in ("last","driftMs")):
            return False
        if grid.get("stable"):
            strength = data.get("strength")
            if (not isinstance(data.get("structure"),dict) or not data.get("seconds")
                    or not data.get("bpm") or "downbeat" not in data
                    or not isinstance(strength,list) or len(strength)!=2
                    or any(type(s) not in (int,float) for s in strength)):
                return False
    # Older grid-only estimates remain usable until a decoder check is requested.
    if "audioCheck" not in data:
        return isinstance(data.get("structure"),dict)
    check = data["audioCheck"]
    if not isinstance(check,dict) or check.get("status") not in ("ok","warning","unreadable"):
        return False
    issues = check.get("issues",[])
    return isinstance(issues,list) and all(isinstance(issue,str) for issue in issues)


def attach(cache, tracks, rows):
    if not cache.is_file():
        return
    with closing(sqlite3.connect(cache,timeout=2)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audio_bars_v3'").fetchone():
            return
        if not tracks:
            return
        query = "SELECT uid,size,stamp,data FROM audio_bars_v3"
        records = (db.execute(query+" WHERE uid=?", (tracks[0]["id"],))
                   if len(tracks)==1 else db.execute(query))
        entries = {uid:(size,stamp,data) for uid,size,stamp,data in records}
    for t,row in zip(tracks,rows):
        entry = entries.get(t["id"])
        if entry and entry[:2] == (t["size"],t["stamp"]):
            data = cached_object(entry[2])
            if valid_analysis(data):
                row["analysis"] = data


def cached(cache, track, path, *, refresh=False):
    def unchanged():
        stat = path.stat()
        if (stat.st_size,stat.st_mtime_ns) != (track["size"],track["stamp"]):
            raise ValueError("changed")
    unchanged()
    row = {}
    if not refresh:
        attach(cache,[track],[row])
    if "audioCheck" in row.get("analysis",{}):
        return row["analysis"]
    result = analyse(path,track["bpm"],track["ms"])
    unchanged()
    cache.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(cache,timeout=2)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS audio_bars_v3 (uid TEXT PRIMARY KEY,size INTEGER,stamp INTEGER,data TEXT)")
        db.execute("INSERT OR REPLACE INTO audio_bars_v3 VALUES (?,?,?,?)",
                   (track["id"],track["size"],track["stamp"],json.dumps(result)))
    return result
