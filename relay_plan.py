"""Run one explicitly selected portal occurrence through the isolated relay adapter."""
from contextlib import closing
from datetime import date, datetime, timedelta
import hashlib
import json
import re
import sqlite3
import time
from zoneinfo import ZoneInfo

from relay_sequence import RATE, audible
from relay_slot import slot


def instant(day, minute, zone):
    local = datetime.combine(day,datetime.min.time())+timedelta(minutes=minute)
    # fold=0 selects the first occurrence of a duplicated autumn time.
    stamp = local.replace(tzinfo=zone,fold=0).timestamp()
    if datetime.fromtimestamp(stamp,zone).replace(tzinfo=None) != local:
        raise ValueError("missing local time")
    return stamp


def window(row, day, zone):
    days = row["days"]
    if (not isinstance(days,list) or not days or
            any(type(d) is not int or d not in range(7) for d in days)):
        raise ValueError("days")
    if row["mode"]=="relay" and not isinstance(row["date"],str):
        raise ValueError("date")
    if row.get("date"):
        once = date.fromisoformat(row["date"])
        if days != [once.weekday()]:
            raise ValueError("date")
        if day != once:
            return None
    if day.weekday() not in days:
        return None
    a,b = row["start"],row["end"]
    if a==b or any(type(m) is not int or m not in range(1440) for m in (a,b)):
        raise ValueError("time")
    start = instant(day,a,zone)
    end = instant(day+timedelta(days=int(b<a)),b,zone)
    margin = [0,0]
    if row["mode"]=="relay":
        margin = [row[key]["ms"] for key in ("intro","outro")]
        if any(type(m) is not int or not 0<m<=120000 for m in margin):
            raise ValueError("jingle duration")
    return start-margin[0]/1000,start,end,end+margin[1]/1000


def planned(workspace, event, day, *, ledger, clips, catalog, source, busy,
            cancelled=lambda:False, wall=time.time, clock=time.monotonic, sleep=time.sleep,
            prepare=None, overlay=None):
    """One ledger per station. Call near cue with trusted adapters, never an arbitrary URL."""
    zone = ZoneInfo("Europe/Zurich")
    key = hashlib.sha256(event.encode()).hexdigest()
    with closing(sqlite3.connect(ledger)) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS relay_log (
            event TEXT, day TEXT, result TEXT, updated INTEGER, PRIMARY KEY(event,day))""")
        def log(result):
            with db:
                db.execute("UPDATE relay_log SET result=?,updated=? WHERE event=? AND day=?",
                           (result,int(wall()),key,day.isoformat()))
        try:
            rules = json.loads(workspace["values"]["musicx.week.v1"])
            if not isinstance(rules,list) or len(rules)>500 or not event:
                raise ValueError("invalid rules")
            row, = [r for r in rules if r["id"]==event and r["mode"]=="relay"]
            bounds = window(row,day,zone)
            if not bounds:
                raise ValueError("not scheduled")
            cue,start,end,finish = bounds
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
            raise ValueError("invalid occurrence") from None
        offset = clock()-wall()
        if clock()<cue+offset-5:
            raise ValueError("too early")
        with db:
            if not db.execute("INSERT OR IGNORE INTO relay_log VALUES (?,?,?,?)",
                              (key,day.isoformat(),"claimed",int(wall()))).rowcount:
                return
        try:
            if clock()>=start+offset or clock()>cue+offset+.25:
                log("missed")
                return
            for other in rules:
                for delta in range(-2,3):
                    if other is row and delta==0:
                        continue
                    span = window(other,day+timedelta(days=delta),zone)
                    if span and span[0]<finish and cue<span[3]:
                        log("conflict")
                        return
            def approved():
                try:
                    return any(item["url"]==row["url"] and item["name"]==row["source"]
                               and item["until"]==row["until"]
                               and finish<=instant(date.fromisoformat(item["until"]),1440,zone)
                               for item in catalog())
                except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
                    return False
            if not approved():
                log("not_approved")
                return
            def occupied():
                try:
                    return busy() is not False
                except (OSError,ValueError,TypeError,KeyError):
                    return True
            def clip(info):
                if not re.fullmatch("[a-f0-9]{24}",info["id"]):
                    raise ValueError("clip id")
                raw = clips[info["id"]]
                if (not isinstance(raw,bytes) or not 0<len(raw)<=120*4*RATE or len(raw)%4
                        or (len(raw)*1000+4*RATE-1)//(4*RATE)!=info["ms"] or not audible(raw)):
                    raise ValueError("invalid clip")
                return raw
            intro,outro = clip(row["intro"]),clip(row["outro"])
            if intro==outro:
                raise ValueError("duplicate clip")
            if prepare and not occupied() and not cancelled():
                prepare(row["url"])
            def feed():
                # The trusted provider selects an already configured source by exact key.
                try:
                    yield from source(row["url"])
                except (KeyError,TypeError):
                    raise ValueError("unavailable provider") from None
            yield from slot(start+offset,end+offset,intro,feed(),outro,approved=approved,
                            busy=occupied,report=log,cancelled=cancelled,clock=clock,
                            sleep=sleep,live=True,overlay=overlay)
        except (ValueError,KeyError,TypeError,OSError,OverflowError):
            log("invalid_input")
        except GeneratorExit:
            log("output_closed")
            raise
