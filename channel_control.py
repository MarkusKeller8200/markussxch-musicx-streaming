"""Loopback dashboard fan-out. Slow listeners never block the encoder."""
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
from collections import deque

import rolling

lock = threading.RLock()
worker = None
clients = set()
timeline = deque(maxlen=4)
cursor = 0
state = {"status":"off"}
history = rolling.STATE.with_name("test-channel.jsonl")
pause_marker = rolling.STATE.with_name("test-channel.paused")
log_lock = threading.Lock()
comparison = None


def log(row):
    with log_lock, history.open("a",encoding="utf8") as file:
        file.write(json.dumps(dict(row,time=time.time()))+"\n")


def status():
    with lock:
        return dict(state, listeners=len(clients), comparison=comparison[0] if comparison else None,
                    manualStop=pause_marker.exists())


def listener_clock(key):
    with lock:
        start = next((c.start for c in clients if key and c.key==key),None)
        return dict(start=start,edge=cursor/24000,windows=list(timeline))


def events(proc):
    samples = []
    for line in proc.stderr:
        try:
            data = json.loads(line)
        except ValueError:
            continue
        with lock:
            if proc is not worker:
                return
            kind = data["event"]
            if kind=="timeline":
                timeline.append(data)
                continue
            if kind=="load":
                state.update(core=data["core"],peakMiB=data["peakMiB"])
                samples.append(data["core"])
                if len(samples)==6 or not state.get("recorded"):
                    data = dict(event="load",core=sum(samples)/len(samples),maxCore=max(samples),
                                duration=5*len(samples),peakMiB=data["peakMiB"])
                    samples.clear()
                    state["recorded"]=True
                else:
                    continue
            elif kind=="plan":
                state.update(plan=data,stage="Titel")
            elif kind=="mix":
                state.update(stage="Übergang",offset=data["offset"])
            elif kind=="played":
                state.update(stage="Titel B")
            elif kind=="error":
                state.update(error=data["kind"])
            try:
                log(data)
            except OSError:
                state["logError"]=True


def broadcast(proc):
    global worker,comparison,cursor
    sample = bytearray()
    tail = b""
    position = 0
    plan = None
    while block := proc.stdout.read(4096):
        with lock:
            if proc is not worker:
                return
            if state["status"]=="stopping":
                continue
            state["status"]="live"
            if state.get("stage")=="Übergang" and plan is None:
                plan = state["plan"]
                offset = state["offset"]
                if offset<position:
                    sample.extend(tail[max(0,len(tail)+offset-position):])
            if plan:
                sample.extend(block[max(0,offset-position):])
                if len(sample)>=24000*(plan["fade"]+8):
                    comparison = (plan,bytes(sample))
                    # Keep recording disabled until the next plan.
                    sample.clear()
                    plan = None
                    if state.get("stage")=="Übergang":
                        state["stage"]="Rückführung"
            position += len(block)
            cursor = position
            tail = (tail+block)[-16384:]
            for client in list(clients):
                try:
                    client.put_nowait(block)
                except queue.Full:
                    clients.discard(client)
    proc.wait()
    with lock:
        if proc is worker:
            worker = None
            state["status"]="off" if state["status"]=="stopping" else "error"
            clients.clear()


def control(action):
    global worker,comparison,cursor
    with lock:
        if action=="recover" and (pause_marker.exists() or worker is not None):
            return status()
        if action in ("start","recover") and worker is None:
            if action=="start":
                pause_marker.unlink(missing_ok=True)
            worker = subprocess.Popen([sys.executable,"-B",str(Path(__file__).with_name("test_channel.py"))],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                creationflags=getattr(subprocess,"BELOW_NORMAL_PRIORITY_CLASS",0)|getattr(subprocess,"CREATE_NO_WINDOW",0))
            state.clear()
            timeline.clear()
            cursor = 0
            state.update(status="starting")
            comparison = None
            for target in (events,broadcast):
                threading.Thread(target=target,args=(worker,),daemon=True).start()
        elif action=="stop":
            pause_marker.touch()
            if worker is not None:
                state["status"]="stopping"
                worker.stdin.close()
        return status()


def listen(handler,key=""):
    client = queue.Queue(36)
    with lock:
        if state["status"]!="live" or len(clients)>=6:
            handler.send_error(503)
            return
        client.key = key
        client.start = cursor/24000
        clients.add(client)
    try:
        handler.headers_for("audio/mpeg")
        while client in clients:
            handler.wfile.write(client.get(timeout=3))
    except (OSError,queue.Empty):
        pass
    finally:
        with lock:
            clients.discard(client)


def compare(side,stamp):
    import shadow_mix
    import smartmix
    with lock:
        if not comparison or str(comparison[0]["stamp"])!=stamp:
            raise ValueError()
        plan,audio = comparison
    if side=="b":
        return audio
    # Same pair and mix onset as B, with the classical linear volume curve.
    radio = rolling.load()
    tracks = {t["id"]:t for t in radio["tracks"]+radio.get("recent",[])}
    a,b = [tracks[key] for key in plan["ids"]]
    pair = dict(end=plan["end"],start=plan["start"],fade=plan["fade"],next=smartmix.media(b))
    return shadow_mix.render(dict(current=a,queue=[b],mix=dict(pair=pair)),"classic")[1]
