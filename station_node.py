"""Autonomous sender. Only the synchronisation thread talks to Core."""
import array
import base64
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import threading
import time
from datetime import datetime, timezone
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

from build_info import metadata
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
        self.core_build = None
        self.radio.repeat_emergency = True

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

    def take(self, now):
        with self.lock:
            state = self.radio.state
            # After a restart skip entries that ended while this sender was down.
            if state["active"] and (state["next"] or 0) < now:
                i = state["index"]
                events = state["active"]["events"]
                while i<len(events) and events[i]["at"]+events[i]["out_ms"]-events[i]["in_ms"]<=now:
                    i += 1
                if i!=state["index"]:
                    self.radio.save(index=i)
            e = self.radio.take(now)
        if e:
            seq = e["sequence"]
            stamp = datetime.fromtimestamp(now/1000,timezone.utc).isoformat(timespec="milliseconds")
            event = dict(event_id=f"{self.radio.station}-{seq}",occurred_at=stamp,
                         type="fallback" if e["fallback"] else "recovered" if e["recovered"] else "started",
                         revision=e["revision"] or 0,track_id=e["track_id"])
            atomic(self.outbox/f"{seq:020d}.json",encode(event).decode())
            atomic(self.root/"status.json",encode(dict(event,build=self.version,core=self.core_build,
                                                       title=e.get("title"),artist=e.get("artist"),
                                                       next_at=e["next_at"])).decode())
        return e


def samples(ms):
    return ms*44100//1000


def pcm(root, entry, tail=b""):
    """Stream stereo PCM with a bounded linear overlap, holding only the outgoing tail."""
    path = root/(entry["sha256"]+".mp3")
    frames = samples(entry["out_ms"]-entry["in_ms"])
    keep = samples(entry["overlap_next_ms"])
    if len(tail)>4*(frames-keep):
        raise ValueError("overlap too large")
    cmd = [decoder(),"-nostdin","-v","error","-protocol_whitelist","file","-ss",
           str(entry["in_ms"]/1000),"-f","mp3","-i",str(path),"-map","0:a:0","-af",
           f"aresample=44100,atrim=end_sample={frames}","-ac","2","-f","s16le","-"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        try:
            if tail:
                old = array.array("h",tail)
                new = array.array("h",proc.stdout.read(len(tail)))
                count = len(old)//2
                if len(old)!=len(new):
                    raise ValueError("short intro")
                for j in range(len(old)):
                    n = j//2
                    new[j] = (old[j]*(count-n)+new[j]*n)//count
                yield new.tobytes()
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


def broadcast(node):
    now = int(time.time()*1000)
    if now < (node.radio.state["next"] or 0):
        raise ValueError("not due")
    key = base64.b64encode(("source:"+os.environ["MUSICX_SOURCE"]).encode()).decode()
    with socket.create_connection(("icecast",8000),timeout=8) as sock:
        sock.sendall(("SOURCE /musicx.mp3 HTTP/1.0\r\nAuthorization: Basic "+key+
                      "\r\nContent-Type: audio/mpeg\r\nIce-Name: MusiCXtream\r\n"
                      "Ice-Public: 0\r\nIce-Bitrate: 192\r\n\r\n").encode())
        with sock.makefile("rb") as reply:
            if b" 200 " not in reply.readline(512):
                raise OSError("source rejected")
        cmd = [decoder(),"-v","error","-nostdin","-re","-f","s16le","-ar","44100","-ac","2",
               "-i","pipe:0","-c:a","libmp3lame","-b:a","192k","-write_xing","0","-f","mp3","pipe:1"]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as enc:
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
                    stream = pcm(node.root,entry,tail)
                    while True:
                        try:
                            enc.stdin.write(next(stream))
                        except StopIteration as finished:
                            tail = finished.value
                            break
                    now = max(entry["next_at"],int(time.time()*1000))
            finally:
                enc.kill()
                pump.join(10)


if __name__=="__main__":
    sender = Sender("/data",os.environ["MXT_STATION"])
    data = Path("/emergency/backup.mp3").read_bytes()
    sha = digest(data)
    atomic_bytes(sender.root/(sha+".mp3"),data)
    sender.radio.approve([dict(track_id="emergency",artist="emergency",sha256=sha)])
    threading.Thread(target=sender.loop,daemon=True).start()
    while True:
        try:
            broadcast(sender)
        except (OSError,ValueError,subprocess.SubprocessError) as error:
            print("Using Icecast reserve:",type(error).__name__,flush=True)
            time.sleep(5)
