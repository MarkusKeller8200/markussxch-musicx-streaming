"""Autonomous sender. Only the synchronisation thread talks to Core."""
import array
import math
import live_input
import base64
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

from build_info import metadata
from station_info import broadcast_name
from local_playout import LocalPlayout, timeline
from radio_files import atomic, decoder
from station_api import digest, encode, atomic_bytes, MAX


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(method, path, data=None, role="sender"):
    url = os.getenv("MXT_CORE","http://core:8080").rstrip("/")
    if url != "http://core:8080" and not url.startswith("https://"):
        raise ValueError("HTTPS required outside Compose")
    req = Request(url+path,data,method=method,headers={
        "Authorization":"Bearer "+os.environ["MXT_"+role.upper()],
        "Content-Type":"audio/mpeg" if path.startswith("/v1/media/") else "application/json"})
    with build_opener(ProxyHandler({}), NoRedirect()).open(req,timeout=180 if method=="PUT" else 15) as response:
        limit = MAX if path.startswith("/v1/media/") else 4*1024*1024
        body = response.read(limit+1)
        if len(body)>limit:
            raise ValueError("response too large")
        return body


class Sender:
    def __init__(self, root, station, fetch=request):
        self.radio = LocalPlayout(root,station)
        self.root = self.radio.root
        self.prefix = "/v1/stations/"+station
        self.fetch = fetch
        self.version = metadata()["label"]
        self.outbox = self.root/"events"
        self.outbox.mkdir(exist_ok=True)
        self.lock = threading.Lock()
        self.live = None
        self.core_build = None
        self.radio.repeat_emergency = True
        # Replay the last committed event after a crash, even if its acknowledgement
        # was lost. The Core uses event_id as a unique key.
        self.journal()

    def journal(self):
        state = self.radio.state
        if state.get("last_event"):
            atomic(self.outbox/f"{state['sequence']:020d}.json",encode(state["last_event"]).decode())

    def sync(self):
        for f in sorted(self.outbox.glob("*.json"))[:100]:
            self.fetch("POST",self.prefix+"/events",f.read_bytes())
            f.unlink()
        self.core_build = json.loads(self.fetch("GET","/v1/status"))["build"]
        plan = json.loads(self.fetch("GET",self.prefix+"/plans/latest"))
        with self.lock:
            current = self.radio.state["pending"] or self.radio.state["active"]
            if current and plan == current["plan"]:
                return False
            if current and plan["revision"] <= current["plan"]["revision"]:
                raise ValueError("old revision")
        events = timeline(plan,self.radio.station,lambda sha: 2**40)
        seen = set()
        for e in events:
            sha = e["sha256"]
            if not isinstance(sha,str) or len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha):
                raise ValueError("digest")
            if e["overlap_next_ms"]>15000:
                raise ValueError("overlap too long")
            if sha in seen:
                continue
            seen.add(sha)
            dest = self.root/(sha+".mp3")
            if dest.is_file() and digest(dest.read_bytes())==sha:
                continue
            if shutil.disk_usage(self.root).free < MAX*2:
                raise OSError("low space")
            body = self.fetch("GET","/v1/media/"+sha)
            if not body or len(body)>MAX or digest(body)!=sha:
                raise ValueError("corrupt download")
            atomic_bytes(dest,body)
        # Full decode in the background. The audio thread only rechecks changed files.
        staged = LocalPlayout(self.root,self.radio.station)
        staged.checked.update(self.radio.checked)
        events = timeline(plan,self.radio.station,staged.duration)
        with self.lock:
            self.radio.checked.update(staged.checked)
            self.radio.save(pending=dict(plan=plan,events=events))
        return True

    def loop(self):
        while True:
            try:
                self.sync()
            except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as exc:
                print("Sync deferred:",type(exc).__name__,flush=True)
            time.sleep(15)

    def record_mix(self, elapsed):
        try:
            atomic(self.root/"mix-time.json",encode(dict(mix_ms=elapsed,at_ms=int(time.time()*1000))).decode())
        except OSError:
            # Measurement is optional. Audio must not depend on this file.
            pass

    def reserve_ms(self):
        state = self.radio.state
        active = state["active"]
        if not active or state["fallback"]:
            return 0
        return sum(e["out_ms"]-e["in_ms"]-e["overlap_next_ms"]
                   for e in active["events"][state["index"]-1:])

    @staticmethod
    def log_missed(schedule, start, stop, now):
        for event in schedule["events"][start:stop]:
            if event.get("fixed_at",event["at"])+event["out_ms"]-event["in_ms"]>now:
                break
            if "gain_db" in event and event["entry_id"].startswith("spot"):
                print(json.dumps(dict(event="spot_missed",reason="elapsed",
                                      revision=schedule["plan"]["revision"],
                                      entry_id=event["entry_id"],at_ms=event.get("fixed_at",event["at"]))),
                      file=sys.stderr,flush=True)

    def pause_rotation(self, frames):
        delay = round(frames*1000/44100)
        with self.lock:
            state = self.radio.state
            active = state["active"]
            if active:
                events = list(active["events"])
                for i in range(state["index"],len(events)):
                    e = events[i]
                    updated = dict(e,at=e["at"]+delay)
                    if "gain_db" in e and e["entry_id"].startswith("spot"):
                        updated.setdefault("fixed_at",e["at"])
                    events[i] = updated
                active = dict(active,events=events)
            self.radio.save(active=active,next=state["next"]+delay)
        return delay

    def take(self, now):
        with self.lock:
            state = self.radio.state
            # After a restart skip entries that ended while this sender was down.
            if state["active"] and (state["next"] or 0) <= now:
                i = state["index"]
                events = state["active"]["events"]
                while i<len(events):
                    event = events[i]
                    at = event.get("fixed_at",event["at"])
                    if at+event["out_ms"]-event["in_ms"]>now:
                        break
                    i += 1
                if i!=state["index"]:
                    # Remove only the delay of expired fixed inserts from the shifted queue.
                    removed = sum(e["out_ms"]-e["in_ms"] for e in events[state["index"]:i]
                                  if "fixed_at" in e and e["at"]+e["out_ms"]-e["in_ms"]>now)
                    active = state["active"]
                    if removed:
                        active = dict(active,events=events[:i]+[dict(e,at=e["at"]-removed) for e in events[i:]])
                    self.radio.save(active=active,index=i)
                    self.log_missed(state["active"],state["index"],i,now)
            e = self.radio.take(now)
            if state["pending"] and not self.radio.state["pending"]:
                self.log_missed(state["pending"],0,None,now)
        if e:
            event = self.radio.state["last_event"]
            self.journal()
            try:
                disk = shutil.disk_usage(self.root)
                free_percent = round(100*disk.free/disk.total,2) if disk.total else None
            except OSError:
                free_percent = None
            atomic(self.root/"status.json",encode(dict(event,build=self.version,core=self.core_build,
                                                       title=e.get("title"),artist=e.get("artist"),
                                                       reserve_ms=self.reserve_ms(),started_ms=now,
                                                       free_percent=free_percent,
                                                       next_at=e["next_at"])).decode())
        return e


def samples(ms):
    return ms*44100//1000


def crossfade(old,new):
    """Blend stereo PCM with correlation compensation and bounded headroom."""
    if not old or len(old)!=len(new) or len(old)%2:
        raise ValueError("invalid stereo overlap")
    # Inspect a decimated copy so a long overlap also fits low-power CPUs.
    a,b=old[::31],new[::31]
    energy=math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
    corr=max(0.,min(1.,sum(x*y for x,y in zip(a,b))/energy)) if energy else 0.
    frames=len(old)//2
    for n in range(frames):
        t=n/max(1,frames-1)
        u=1.-t
        scale=1./math.sqrt(u*u+t*t+2*u*t*corr)
        j=2*n
        left=old[j]*u+new[j]*t
        right=old[j+1]*u+new[j+1]*t
        scale=min(scale,32767/max(1.,abs(left),abs(right)))
        new[j]=round(left*scale)
        new[j+1]=round(right*scale)
    return new.tobytes()


def pcm(root, entry, tail=b"", measured=None, mixer=crossfade):
    """Stream stereo PCM with a bounded linear overlap, holding only the outgoing tail."""
    path = root/(entry["sha256"]+".mp3")
    frames = samples(entry["out_ms"]-entry["in_ms"])
    keep = samples(entry["overlap_next_ms"])
    if len(tail)>4*(frames-keep):
        # A short backup or a new revision may have a shorter intro than
        # the outgoing plan expected. Keep the new material on schedule.
        tail = tail[:4*(frames-keep)]
    filters = f"aresample=44100,atrim=end_sample={frames}"
    if "gain_db" in entry:
        gain = entry["gain_db"]
        if type(gain) is not int or not -24<=gain<=0:
            raise ValueError("invalid insert gain")
        ramp = min(441, frames//2)
        filters += f",volume={gain}dB,afade=t=in:ns={ramp},afade=t=out:ss={frames-ramp}:ns={ramp}"
    cmd = [decoder(),"-nostdin","-v","error","-protocol_whitelist","file","-ss",
           str(entry["in_ms"]/1000),"-f","mp3","-i",str(path),"-map","0:a:0","-af",
           filters,"-ac","2","-f","s16le","-"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        try:
            if tail:
                old = array.array("h",tail)
                new = array.array("h",proc.stdout.read(len(tail)))
                started = time.monotonic()
                mixed = mixer(old,new)
                if len(mixed) != len(tail):
                    raise ValueError("wrong overlap size")
                elapsed = round(1000*(time.monotonic()-started),2)
                if measured:
                    measured(elapsed)
                yield mixed
            left = (frames-keep)*4-len(tail)
            while left:
                chunk = proc.stdout.read(min(left,32768))
                if not chunk:
                    raise ValueError("short audio")
                yield chunk
                left -= len(chunk)
            end = proc.stdout.read(keep*4)
            if len(end)!=keep*4 or proc.wait(timeout=10):
                raise ValueError("incomplete decode")
            return end
        finally:
            if proc.poll() is None:
                proc.kill()


def source_lock(root):
    # Linux Compose volumes are local. A process exit releases the lock even on SIGKILL.
    import fcntl
    stream=(root/"source.lock").open("a+b")
    try:
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return stream
    except BaseException:
        stream.close()
        raise


def output_rate():
    rate = os.getenv("MXT_BITRATE", "192")
    if rate not in ("128", "192", "256", "320"):
        raise ValueError("Invalid MXT_BITRATE")
    return rate


def broadcast(node):
    rate = output_rate()
    now = int(time.time()*1000)
    if now < (node.radio.state["next"] or 0):
        raise ValueError("not due")
    key = base64.b64encode(("source:"+os.environ["MUSICX_SOURCE"]).encode()).decode()
    with socket.create_connection(("icecast",8000),timeout=8) as sock:
        sock.sendall(("SOURCE /musicx.mp3 HTTP/1.0\r\nAuthorization: Basic "+key+
                      "\r\nContent-Type: audio/mpeg\r\nIce-Name: "+broadcast_name()+"\r\n"
                      f"Ice-Public: 0\r\nIce-Bitrate: {rate}\r\n\r\n").encode())
        with sock.makefile("rb") as reply:
            if b" 200 " not in reply.readline(512):
                raise OSError("source rejected")
        cmd = [decoder(),"-v","error","-nostdin","-re","-f","s16le","-ar","44100","-ac","2",
               "-i","pipe:0","-c:a","libmp3lame","-b:a",rate+"k","-write_xing","0","-f","mp3","pipe:1"]
        with source_lock(node.root), subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as enc:
            def relay():
                try:
                    while block := enc.stdout.read(4096):
                        sock.sendall(block)
                except OSError:
                    enc.kill()
            pump = threading.Thread(target=relay,daemon=True)
            pump.start()
            try:
                tail = b""
                while True:
                    entry = node.take(now)
                    if entry is None:
                        raise ValueError("waiting for next boundary")
                    extra = 0
                    stream = pcm(node.root,entry,tail,node.record_mix)
                    while True:
                        try:
                            music = next(stream)
                            if node.live is None:
                                enc.stdin.write(music)
                            else:
                                extra += node.live.write(music,enc.stdin)
                        except StopIteration as finished:
                            tail = finished.value
                            break
                    if extra:
                        entry["next_at"] += node.pause_rotation(extra)
                    now = max(entry["next_at"],int(time.time()*1000))
            finally:
                enc.kill()
                pump.join(10)


def maintain_broadcast(node):
    """Leave Icecast's reserve in place while the primary source cannot connect."""
    delay = 5
    while True:
        remaining = (node.radio.state["next"] or 0)/1000 - time.time()
        if remaining > 0:
            # A planned future boundary is not a connection failure.
            time.sleep(min(remaining, 5))
            continue
        started = time.monotonic()
        try:
            broadcast(node)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            if time.monotonic() - started >= 300:
                delay = 5
            print("Using Icecast reserve:", type(error).__name__, "retry in", delay, "s", flush=True)
            time.sleep(delay)
            delay = min(60, 2*delay)


if __name__=="__main__":
    output_rate()
    sender = Sender("/data",os.environ["MXT_STATION"])
    data = Path("/emergency/backup.mp3").read_bytes()
    sha = digest(data)
    atomic_bytes(sender.root/(sha+".mp3"),data)
    sender.radio.approve([dict(track_id="emergency",artist="emergency",sha256=sha)])
    threading.Thread(target=sender.loop,daemon=True).start()
    sender.live = live_input.start(sender.root)
    maintain_broadcast(sender)
