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


def analyse_signal(bass, level, bpm):
    info = smartmix.structure(level)
    if not bpm or not 65 <= bpm <= 200:
        bpm = estimate_bpm(bass)
        source = "audio"
    else:
        source = "id3"
    result = dict(intro=info["intro"], outro=info["outro"] if info["outro"] < len(level)//100 else None,
                  bpm=bpm, tempoSource=source if bpm else None, grid=None, downbeat=None)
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
    if not 30000 <= ms <= 1800000:
        raise ValueError("duration")
    bass, level = smartmix.envelope(path, decoder=exe)
    if abs(len(level)*10-ms)>3000:
        raise ValueError("duration")
    return analyse_signal(bass,level,bpm)


def attach(cache, tracks, rows):
    if not cache.is_file():
        return
    with closing(sqlite3.connect(cache,timeout=2)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='audio_v1'").fetchone():
            return
        if not tracks:
            return
        query = "SELECT uid,size,stamp,data FROM audio_v1"
        records = (db.execute(query+" WHERE uid=?", (tracks[0]["id"],))
                   if len(tracks)==1 else db.execute(query))
        entries = {uid:(size,stamp,data) for uid,size,stamp,data in records}
    for t,row in zip(tracks,rows):
        entry = entries.get(t["id"])
        if entry and entry[:2] == (t["size"],t["stamp"]):
            row["analysis"] = json.loads(entry[2])


def cached(cache, track, path):
    def unchanged():
        stat = path.stat()
        if (stat.st_size,stat.st_mtime_ns) != (track["size"],track["stamp"]):
            raise ValueError("changed")
    unchanged()
    row = {}
    attach(cache,[track],[row])
    if "analysis" in row:
        return row["analysis"]
    result = analyse(path,track["bpm"],track["ms"])
    unchanged()
    cache.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(cache,timeout=2)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS audio_v1 (uid TEXT PRIMARY KEY,size INTEGER,stamp INTEGER,data TEXT)")
        db.execute("INSERT OR REPLACE INTO audio_v1 VALUES (?,?,?,?)",
                   (track["id"],track["size"],track["stamp"],json.dumps(result)))
    return result
