"""Select an occurrence from an explicitly released station plan. No URL fetching."""
from contextlib import closing
from datetime import date, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time
import wave
from zoneinfo import ZoneInfo

from relay_plan import planned, window
from relay_sequence import RATE, audible


def rules_of(snapshot):
    rules = json.loads(snapshot["values"]["musicx.week.v1"])
    if not isinstance(rules,list) or len(rules)>500:
        raise ValueError("invalid plan")
    ids = set()
    for row in rules:
        key = row["id"]
        if not isinstance(key,str) or not key or key in ids:
            raise ValueError("ambiguous event")
        ids.add(key)
    return rules


def release(snapshot, path):
    """Trusted operator action. Only copy scheduling fields, never the entire workspace."""
    rows = []
    for rule in rules_of(snapshot):
        item = {key:rule[key] for key in ("id","mode","days","start","end")}
        if rule["mode"]=="relay":
            item.update({key:rule[key] for key in ("date","source","url","until")})
            for kind in ("intro","outro"):
                item[kind] = {key:rule[kind][key] for key in ("id","ms")}
        rows.append(item)
    data = json.dumps(rows).encode()
    if len(data)>1048576:
        raise ValueError("plan too large")
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
            out.close()
            os.replace(out.name,path)
        finally:
            out.close()
            Path(out.name).unlink(missing_ok=True)


class WavClips:
    def __init__(self, folder):
        self.folder = Path(folder).resolve(strict=True)

    def __getitem__(self, key):
        if not re.fullmatch("[0-9a-f]{24}",key):
            raise ValueError("clip id")
        return self._load(self.folder/(key+".wav"))

    def announcements(self):
        return self._load(self.folder/"intro.wav"),self._load(self.folder/"outro.wav")

    def _load(self,path):
        if path.resolve(strict=True)!=path or not path.is_file() or path.stat().st_size>22000000:
            raise ValueError("invalid path")
        try:
            with wave.open(str(path),"rb") as f:
                frames = f.getnframes()
                if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getcomptype())!=(2,2,RATE,"NONE"):
                    raise ValueError("expected stereo PCM16 at 44100 Hz")
                if not 0<frames<=120*RATE:
                    raise ValueError("invalid length")
                pcm = f.readframes(frames)
                if len(pcm)!=frames*4 or not audible(pcm):
                    raise ValueError("missing audio")
                return pcm
        except (wave.Error,EOFError) as exc:
            raise ValueError("invalid WAV") from exc


def upcoming(snapshot, now, ledger):
    """Return the earliest unclaimed cue, including intros before midnight."""
    zone = ZoneInfo("Europe/Zurich")
    today = datetime.fromtimestamp(now,zone).date()
    used = set()
    if Path(ledger).exists():
        with closing(sqlite3.connect(ledger)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='relay_log'").fetchone():
                used.update(db.execute("SELECT event,day FROM relay_log WHERE day>=?",
                                       (str(today-timedelta(days=1)),)))
    choices = []
    for rule in rules_of(snapshot):
        if rule["mode"]!="relay":
            continue
        key = hashlib.sha256(rule["id"].encode()).hexdigest()
        days = ([date.fromisoformat(rule["date"])] if rule["date"] else
                [today+timedelta(days=i) for i in range(-1,9)])
        for day in days:
            if (key,str(day)) in used:
                continue
            try:
                span = window(rule,day,zone)
            except ValueError as exc:
                if str(exc)=="missing local time":
                    continue
                raise
            if span and span[3]>now:
                choices.append((span[0],rule["id"],day))
    return min(choices,default=None)


def wait_for_plan(path, ledger, *, timeout=120, stopped=lambda:False):
    """Poll the operator-owned file until a cue is within the five-second setup window."""
    deadline = time.monotonic()+timeout
    while not stopped() and time.monotonic()<deadline:
        delay = .5
        if path.is_file():
            with path.open("rb") as f:
                data = f.read(1048577)
            if len(data)>1048576:
                raise ValueError("oversize schedule")
            snapshot = {"values":{"musicx.week.v1":data.decode()}}
            now = time.time()
            item = upcoming(snapshot,now,ledger)
            if item:
                cue,event,day = item
                if cue-now<=2:
                    return data,snapshot,cue,event,day
                delay = min(delay,cue-now-2)
        time.sleep(min(delay,max(0,deadline-time.monotonic())))
    return None


def dispatch(selection, path, ledger, folder, *, catalog, source, busy, cancelled=lambda:False,
             prepare=None, overlay=None):
    data,snapshot,cue,event,day = selection
    def withdrawn():
        try:
            with path.open("rb") as f:
                return f.read(len(data)+1)!=data or cancelled()
        except OSError:
            return True
    yield from planned(snapshot,event,day,ledger=ledger,clips=WavClips(folder),catalog=catalog,
                       source=source,busy=busy,cancelled=withdrawn,prepare=prepare,overlay=overlay)
