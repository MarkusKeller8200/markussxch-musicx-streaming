"""Loopback listener. Only the live mount and current artwork are exposed."""
import json
import hashlib
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import station_read as dashboard
import telemetry
import station_info
import stream_probe as probe

ROOT = Path(__file__).resolve().parent / "site"
PORT = 18082
ASSETS = {"/station.css":("station.css","text/css"),
          "/":("player.html","text/html; charset=utf-8"),
          "/embed":("player.html","text/html; charset=utf-8"),
          "/player.js":("player.js","text/javascript"),
          "/player.css":("player.css","text/css"),
          "/SpaceGrotesk.ttf": ("SpaceGrotesk.ttf", "font/ttf"),
         "/symbol.jpg":("symbol.jpg","image/jpeg")}
lock = threading.Lock()
cache = {}


def align(key):
    try:
        folder = Path(dashboard.rolling.load()["folder"])
        if (folder.resolve().parent != dashboard.rolling.STATE.parent.resolve()
                or not folder.name.startswith("radio-")):
            return
        ref = probe.source_audio(folder,key[1],"A")
        with dashboard.upstream(dashboard.MOUNT) as stream, telemetry.connection(probe=True):
            data = stream.read(8*24000)
            sampled = time.monotonic()
        audio = probe.decode(data)
        pos = probe.locate(ref,audio[-probe.WINDOW:])
        if pos is not None:
            with lock:
                if cache.get("key") == key:
                    cache["origin"] = sampled - (pos+probe.WINDOW)/probe.RATE
                    cache["attempts"] = 3
    except (OSError,KeyError,ValueError,probe.subprocess.SubprocessError):
        pass
    finally:
        with lock:
            if cache.get("busy") == key:
                cache.pop("busy",None)


def track_times(info, song):
    now = time.monotonic()
    key = info.get("stream_start_iso8601"),song.get("id")
    if not key[0] or not re.fullmatch("[a-f0-9]{1,24}",key[1] or "") or not song.get("ms"):
        return None
    if key != cache.get("key"):
        previous = cache.get("key")
        known = (previous and previous[0]==key[0] and cache.get("next")==key[1]
                 and now-cache["seen"] < 10)
        origin = (now+cache["seen"])/2-cache["cue"] if known else None
        cache.update(key=key,origin=origin,retry=0,attempts=0)
    pair = (info.get("mix") or {}).get("pair") or {}
    queue = info.get("queue") or [{}]
    cache.update(seen=now,next=queue[0].get("id"),cue=pair.get("start",0))
    if (not cache.get("busy") and now>=cache["retry"] and cache["attempts"]<3
            and str(info.get("bitrate"))=="192"):
        cache.update(busy=key,retry=now+25,attempts=cache["attempts"]+1)
        threading.Thread(target=align,args=(key,),daemon=True).start()
    length = song["ms"]/1000
    return dict(length=length,end=pair.get("end",length),fade=pair.get("fade",4),
                position=None if cache["origin"] is None else max(0,now-cache["origin"]))


def approved(uid):
    """Explicit approval is tied to the exact bytes of a local catalogue entry."""
    try:
        if not uid or not re.fullmatch("[a-f0-9]{24}",uid):
            return {}
        permissions = json.loads(Path(os.environ["MXT_LYRICS_FILE"]).read_bytes())
        expected = permissions[uid]
        catalog = dashboard.library.load()
        row = next(t for t in catalog["tracks"] if t["id"] == uid)
        path = Path(row["path"]).resolve(strict=True)
        if not path.is_relative_to(Path(catalog["root"]).resolve(strict=True)) or path.suffix.lower() != ".mp3":
            return {}
        with path.open("rb") as source:
            fingerprint = hashlib.sha256()
            while block := source.read(262144):
                fingerprint.update(block)
            if fingerprint.hexdigest() != expected:
                return {}
            source.seek(0)
            return dashboard.lyrics.read(source)
    except (KeyError, ValueError, OSError, TypeError, StopIteration, RecursionError):
        return {}


def current():
    with lock:
        if time.monotonic() < cache.get("until",0):
            data = cache["data"]
            if data.get("timing") and cache.get("origin") is not None:
                return dict(data,timing=dict(data["timing"],position=time.monotonic()-cache["origin"]))
            return data
        try:
            info = dashboard.live_info()
            song = info.get("current") or {}
            data = dict(live=bool(info.get("live")),title=song.get("title") or info.get("title"),
                        artist=song.get("artist") or info.get("artist"),
                        cover=song.get("id") if song.get("cover") else None,
                        bitrate=info.get("bitrate"))
            timing = track_times(info,song) if data["live"] else None
            if timing:
                data["timing"] = timing
        except (ValueError, OSError, KeyError, TypeError, AttributeError):
            data = dict(live=False)
        cache["lyrics_id"] = song.get("id") if data.get("live") else None
        cache.update(data=data,until=time.monotonic()+2)
        return data


def listener_slots(raw):
    """Reserve two upstream connections for the monitor and audio probes."""
    if not re.fullmatch(r"[1-9][0-9]{0,2}", raw) or not 3 <= int(raw) <= 512:
        raise ValueError("MXT_CLIENTS must be between 3 and 512")
    return threading.BoundedSemaphore(int(raw) - 2)


class Listener(BaseHTTPRequestHandler):
    slots = listener_slots(os.environ.get("MXT_CLIENTS", "12"))

    def headers_for(self, mime, size=None, embed=False):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cross-Origin-Resource-Policy","cross-origin" if embed else "same-origin")
        ancestors = "'self' http: https:" if embed else "'none'"
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors "+ancestors)
        if size is not None:
            self.send_header("Content-Length", str(size))
        self.end_headers()

    def do_GET(self):
        path = self.path.partition("?")[0]
        if self.headers.get_all("Host") != [getattr(type(self),"tls_host",f"127.0.0.1:{self.server.server_port}")]:
            self.send_error(403)
            return
        if path in ASSETS:
            name, mime = ASSETS[path]
            body = (ROOT/name).read_bytes()
            if name == "player.html":
                station = station_info.settings().get("name")
                if station:
                    from html import escape
                    title = escape(station)
                    body = body.decode().replace("MusiCXtream · Live Radio", title+" · Live Radio").replace(
                        "MusiCXtream Radio", title).replace("<!-- sender -->", title).encode()
            elif name == "symbol.jpg":
                body = station_info.logo() or body
            elif name == "player.css":
                body += station_info.colors(station_info.settings())
        elif path == "/info":
            body, mime = station_info.page(), "text/html; charset=utf-8"
        elif path == "/now":
            body = json.dumps(current()).encode()
            mime = "application/json"
        elif path == "/lyrics":
            data = current()
            with lock:
                uid = cache.get("lyrics_id")
            item = approved(uid)
            if item and uid == cache.get("lyrics_id"):
                item = dict(item,title=data.get("title"),artist=data.get("artist"))
            else:
                item = {}
            body = json.dumps(item).encode()
            mime = "application/json"
        elif path == dashboard.MOUNT:
            if not self.slots.acquire(blocking=False):
                self.send_response(503)
                self.send_header("Retry-After", "10")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            try:
                try:
                    stream = dashboard.upstream(path)
                except OSError:
                    self.send_error(503)
                    return
                address = telemetry.peer(self.client_address[0], self.headers)
                with stream, telemetry.connection(address) as heartbeat:
                    self.headers_for("audio/mpeg")
                    try:
                        while block := stream.read(4096):
                            self.wfile.write(block)
                            heartbeat()
                    except OSError:
                        pass
                return
            finally:
                self.slots.release()
        elif re.fullmatch(r"/cover/[a-f0-9]{24}",path) and current().get("cover")==path[7:]:
            dashboard.serve_track(self,"cover",path[7:])
            return
        else:
            self.send_error(404)
            return
        self.headers_for(mime,len(body),path=="/embed")
        self.wfile.write(body)


if __name__=="__main__":
    from musicx_launcher import serve
    with ThreadingHTTPServer(("127.0.0.1",PORT), Listener) as server:
        print(f"MusiCX Player · http://127.0.0.1:{PORT}/",flush=True)
        serve(server, "player")
