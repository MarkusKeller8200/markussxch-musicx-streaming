"""Isolated Core v0.1 acceptance harness. No network or live rotation writes."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from radio_files import atomic, decoder


def utc_ms(value):
    if not isinstance(value,str) or not re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,3})?(?:Z|\+00:00)",value):
        raise ValueError("UTC timestamp required")
    delta = datetime.fromisoformat(value.replace("Z","+00:00"))-datetime(1970,1,1,tzinfo=timezone.utc)
    return delta.days*86400000+delta.seconds*1000+delta.microseconds//1000


def identifier(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",value):
        raise ValueError("invalid identifier")
    return value


def timeline(plan, station, duration):
    if (not isinstance(plan,dict) or plan.get("schema_version")!="0.1"
            or plan.get("station_id")!=station or type(plan.get("revision")) is not int
            or plan["revision"]<1 or not isinstance(plan.get("entries"),list)
            or not 1<=len(plan["entries"])<=10000):
        raise ValueError("invalid plan")
    at = utc_ms(plan.get("starts_at"))
    events, seen, previous = [],set(),0
    for e in plan["entries"]:
        if not isinstance(e,dict) or identifier(e.get("entry_id")) in seen:
            raise ValueError("invalid or duplicate entry")
        seen.add(e["entry_id"])
        identifier(e.get("track_id"))
        begin,end,overlap = (e.get(k) for k in ("in_ms","out_ms","overlap_next_ms"))
        if (not all(type(v) is int for v in (begin,end,overlap))
                or not 0<=begin<end or overlap<0 or max(previous,overlap)>=end-begin
                or previous+overlap>end-begin or end>duration(e.get("sha256"))):
            raise ValueError("invalid cut or overlap")
        if "gain_db" in e and (type(e["gain_db"]) is not int or not -24<=e["gain_db"]<=0):
            raise ValueError("invalid insert gain")
        expiry = utc_ms(e["expires_at"]) if e.get("expires_at") is not None else None
        events.append(dict(e,at=at,expires=expiry))
        at += end-begin-overlap
        previous = overlap
    if previous:
        raise ValueError("last overlap must be zero")
    return events


class LocalPlayout:
    """Single local scheduler. Call take() at a track boundary, in UTC ms."""

    def __init__(self, root, station="musicx-pilot"):
        self.root = Path(root).resolve(strict=True)
        self.station = identifier(station)
        self.path = self.root/("state-"+station+".json")
        self.state = json.loads(self.path.read_bytes()) if self.path.exists() else {
            "active":None,"pending":None,"index":0,"next":None,"history":[],
            "approved":[],"blocked":[],"fallback":False,"sequence":0,"cursor":0}
        self.checked = {}
        self.repeat_emergency = False

    def duration(self, digest):
        if not isinstance(digest,str) or not re.fullmatch("[0-9a-f]{64}",digest):
            raise ValueError("invalid digest")
        path = self.root/(digest+".mp3")
        if path.is_symlink() or not path.is_file() or path.resolve().parent!=self.root:
            raise ValueError("media missing")
        stat = path.stat()
        key = (digest,stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns)
        if key in self.checked:
            return self.checked[key]
        if not 0<stat.st_size<=64*1024*1024:
            raise ValueError("media size")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError("checksum mismatch")
        exe = decoder()
        if not exe:
            raise OSError("FFmpeg fehlt")
        # Decode to a null sink, retaining only a duration counter.
        output = subprocess.run([exe,"-v","error","-xerror","-nostdin","-threads","1",
            "-protocol_whitelist","file","-f","mp3","-i",str(path),"-map","0:a:0",
            "-af","asetpts=N/SR/TB","-progress","pipe:1","-f","null","-"],
            capture_output=True,check=True,timeout=60).stdout
        ends = re.findall(rb"out_time_us=(\d+)",output)
        after = path.stat()
        if (not ends or int(ends[-1])<1000 or
                (digest,after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=key):
            raise ValueError("invalid audio")
        self.checked[key] = int(ends[-1])//1000
        return self.checked[key]

    def save(self, **updates):
        candidate = dict(self.state,**updates)
        atomic(self.path,json.dumps(candidate,allow_nan=False))
        self.state = candidate

    def submit(self, plan):
        events = timeline(plan,self.station,self.duration)
        current = self.state["pending"] or self.state["active"]
        if current:
            if plan==current["plan"]:
                return False
            if plan["revision"]<=current["plan"]["revision"]:
                raise ValueError("stale or conflicting revision")
        self.save(pending=json.loads(json.dumps(dict(plan=plan,events=events))))
        return True

    def approve(self, tracks):
        # Local authorisation is never derived from a downloaded schedule.
        approved = []
        for t in tracks:
            approved.append(dict(track_id=identifier(t["track_id"]),sha256=t["sha256"],
                                 artist=identifier(t["artist"]),in_ms=0,
                                 out_ms=self.duration(t["sha256"]),overlap_next_ms=0))
        if any(len({e[k] for e in approved})!=len(approved) for k in ("track_id","sha256")):
            raise ValueError("duplicate local approval")
        self.save(approved=approved,cursor=0)

    def block(self, ids):
        blocked = {identifier(i) for i in ids}
        self.save(blocked=sorted(blocked))

    def take(self, now):
        s = self.state
        if type(now) is not int:
            raise ValueError("integer clock required")
        if s["next"] is not None and now<s["next"]:
            return None
        active,pending,index = s["active"],s["pending"],s["index"]
        switched = False
        if pending and pending["events"][0]["at"]<=now:
            try:
                timeline(pending["plan"],self.station,self.duration)
            except (ValueError,OSError,subprocess.SubprocessError):
                pending = None
            else:
                events = pending["events"]
                first = next((i for i,e in enumerate(events)
                              if e["at"]+e["out_ms"]-e["in_ms"]-e["overlap_next_ms"]>now),None)
                if first is not None:
                    active,index = pending,first
                    switched = True
                pending = None
        blocked = set(s["blocked"])
        for item in s["approved"]:
            if item["track_id"] in blocked:
                blocked.add(item["sha256"])
        def allowed(e):
            if e["track_id"] in blocked or e["sha256"] in blocked:
                return False
            try:
                return self.duration(e["sha256"])>=e["out_ms"]
            except (ValueError,OSError,subprocess.SubprocessError):
                return False
        entry = None
        if switched and s["history"]:
            last = s["history"][-1]
            while index<len(active["events"]) and any(
                    active["events"][index][k]==last[k] for k in ("track_id","sha256")):
                index += 1
        if active and index<len(active["events"]):
            e = active["events"][index]
            index += 1
            if e["expires"] is not None and now>=e["expires"]:
                blocked.update((e["sha256"],e["track_id"]))
            elif allowed(e):
                entry = e
        fallback = entry is None
        cursor,pool = s["cursor"],s["approved"]
        if fallback:
            for _ in pool:
                candidate = pool[cursor]
                cursor = (cursor+1)%len(pool)
                if not (self.repeat_emergency and len(pool)==1) and any(candidate[k]==h.get(k) for h in s["history"] for k in ("track_id","sha256","artist")):
                    continue
                if allowed(candidate):
                    entry = candidate
                    break
            if not entry:
                raise ValueError("no authorised replacement")
        played = {k:entry.get(k) for k in ("track_id","sha256","artist")}
        for t in pool:
            if t["sha256"]==entry["sha256"] or t["track_id"]==entry["track_id"]:
                played["artist"] = t["artist"]
                break
        history = (s["history"]+[played])[-6:]
        next_at = now+entry["out_ms"]-entry["in_ms"]-entry["overlap_next_ms"]
        event = dict(event_id=f"{self.station}-{s['sequence']+1}",
                     occurred_at=datetime.fromtimestamp(now/1000,timezone.utc).isoformat(timespec="milliseconds"),
                     type="fallback" if fallback else "recovered" if s["fallback"] else "started",
                     revision=active["plan"]["revision"] if active else 0,track_id=entry["track_id"])
        self.save(last_event=event,active=active,pending=pending,index=index,history=history,next=next_at,
                  fallback=fallback,sequence=s["sequence"]+1,cursor=cursor)
        return dict(entry,started=now,next_at=next_at,sequence=self.state["sequence"],
                    revision=active["plan"]["revision"] if active else None,
                    fallback=fallback,recovered=s["fallback"] and not fallback)
