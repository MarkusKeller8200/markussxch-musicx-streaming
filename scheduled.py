"""Opt-in station schedule. One consumer owns both spontaneous and planned audio."""
from datetime import date
from hashlib import sha256
import queue
import threading
import time
from zoneinfo import ZoneInfo

from adhoc import command, defaults
from relay_dispatch import dispatch, rules_of, upcoming
from relay_plan import instant, window
from relay_sequence import audible
from relay_sources import approved


def ticket(data,event,day):
    return day.isoformat()+"/"+sha256(data+b"\0"+event.encode()).hexdigest()


def permission(key):
    """Reconstruct the authorised source inside the adapter. Never trust a supplied URL."""
    path = command().with_name("schedule.json")
    with path.open("rb") as f:
        data = f.read(1048577)
    if len(data)>1048576:
        raise ValueError("plan too large")
    day = date.fromisoformat(key.split("/")[0])
    rules = rules_of({"values":{"musicx.week.v1":data.decode()}})
    row, = [r for r in rules if r["mode"]=="relay" and ticket(data,r["id"],day)==key]
    zone = ZoneInfo("Europe/Zurich")
    cue,_,end,finish = window(row,day,zone)
    now = time.time()
    source = {k:row[k] for k in ("url","until")}
    source["name"] = row["source"]
    def allowed():
        with path.open("rb") as f:
            return f.read(len(data)+1)==data and source in approved()
    if (not cue-5<=now<=cue+.25 or
            finish>instant(date.fromisoformat(source["until"]),1440,zone) or not allowed()):
        raise ValueError("not released")
    return source,time.monotonic()+end-now,allowed


def poll(feed,remote,announcement):
    path = command().with_name("schedule.json")
    ledger = feed.state.with_name("relay.sqlite3")
    try:
        with path.open("rb") as f:
            data = f.read(1048577)
    except FileNotFoundError:
        return
    if len(data)>1048576:
        raise ValueError("plan too large")
    snapshot = {"values":{"musicx.week.v1":data.decode()}}
    now = time.time()
    item = upcoming(snapshot,now,ledger)
    if not item or item[0]>now+4.5:
        return
    cue,event,day = item
    duck = defaults()["duck"]
    feed.busy = True
    feed.label = "Prüfe geplanten Fremdstream"
    class LiveQueue(queue.Queue):
        def put_nowait(self,data):
            super().put_nowait((time.monotonic(),data))
    samples,done = LiveQueue(2),threading.Event()
    def prepare(url):
        threading.Thread(target=remote,args=("plan/"+ticket(data,event,day),samples,done),
                         daemon=True).start()
    def latest(timeout):
        part = samples.get(timeout=timeout)
        while True:
            try:
                part = samples.get_nowait()
            except queue.Empty:
                at,data = part
                if time.monotonic()-at>.35:
                    raise queue.Empty
                return data
    def signal(url):
        try:
            first = latest(0)
            if done.is_set() or not audible(first):
                return
            yield first
            while not done.is_set():
                part = latest(.35)
                if done.is_set():
                    return
                yield part
        except queue.Empty:
            return
    def overlay(audio,offset,total,returning):
        return announcement(audio,offset,total,returning,duck)
    try:
        blocks = dispatch((data,snapshot,cue,event,day),path,ledger,path.parent/"clips",
                          catalog=approved,source=signal,busy=feed.owner.locked,
                          prepare=prepare,overlay=overlay)
        for block in blocks:
            # Keep the live edge close to playout, even during a long announcement.
            limit = time.monotonic()+2
            while feed.buffer.qsize()>=2:
                if time.monotonic()>=limit:
                    raise queue.Full
                time.sleep(.01)
            feed.label = "Geplanter Fremdstream"
            feed.buffer.put(block,timeout=2)
        feed.label = "Bereit"
    finally:
        done.set()
