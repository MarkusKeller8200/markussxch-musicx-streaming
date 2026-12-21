"""Loopback listener. Only the live mount and current artwork are exposed."""
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import dashboard

ROOT = Path(__file__).resolve().parent / "site"
PORT = 18082
ASSETS = {"/":("player.html","text/html; charset=utf-8"),
          "/embed":("player.html","text/html; charset=utf-8"),
          "/player.js":("player.js","text/javascript"),
          "/player.css":("player.css","text/css"),
          "/symbol.jpg":("symbol.jpg","image/jpeg")}
lock = threading.Lock()
cache = {}


def current():
    with lock:
        if time.monotonic() < cache.get("until",0):
            return cache["data"]
        try:
            info = dashboard.live_info()
            song = info.get("current") or {}
            data = dict(live=bool(info.get("live")),title=song.get("title") or info.get("title"),
                        artist=song.get("artist") or info.get("artist"),
                        cover=song.get("id") if song.get("cover") else None,
                        bitrate=info.get("bitrate"))
        except (ValueError, OSError, KeyError, TypeError, AttributeError):
            data = dict(live=False)
        cache.update(data=data,until=time.monotonic()+2)
        return data


class Listener(BaseHTTPRequestHandler):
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
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(403)
            return
        if path in ASSETS:
            name, mime = ASSETS[path]
            body = (ROOT/name).read_bytes()
        elif path == "/now":
            body = json.dumps(current()).encode()
            mime = "application/json"
        elif path == dashboard.MOUNT:
            try:
                stream = dashboard.upstream(path)
            except OSError:
                self.send_error(503)
                return
            with stream:
                self.headers_for("audio/mpeg")
                try:
                    while block := stream.read(4096):
                        self.wfile.write(block)
                except OSError:
                    pass
            return
        elif re.fullmatch(r"/cover/[a-f0-9]{24}",path) and current().get("cover")==path[7:]:
            dashboard.Monitor.serve_track(self,"cover",path[7:])
            return
        else:
            self.send_error(404)
            return
        self.headers_for(mime,len(body),path=="/embed")
        self.wfile.write(body)


if __name__=="__main__":
    with ThreadingHTTPServer(("127.0.0.1",PORT), Listener) as server:
        print(f"MusiCX Player · http://127.0.0.1:{PORT}/",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
