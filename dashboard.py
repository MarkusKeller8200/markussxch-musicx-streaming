"""Read-only MusiCX monitor for the local Docker pilot."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, ProxyHandler

HOST = "127.0.0.1"
PORT = 18081
ICECAST = "http://127.0.0.1:18000"
MOUNT = "/musicx.mp3"
ROOT = Path(__file__).resolve().parent
FILES = {"/": ("dashboard/index.html", "text/html; charset=utf-8"),
         "/ui.css": ("dashboard/ui.css", "text/css"),
         "/ui.js": ("dashboard/ui.js", "text/javascript"),
         "/symbol.jpg": ("site/symbol.jpg", "image/jpeg")}


def snapshot(payload):
    stats = payload["icestats"]
    sources = stats.get("source") or []
    if isinstance(sources, dict):
        sources = [sources]
    info = {"online": True, "live": False, "server": stats.get("server_id")}
    for source in sources:
        if urlsplit(source.get("listenurl") or "").path == MOUNT:
            info.update(live=True, **{k: source.get(k) for k in (
                "listeners", "bitrate", "listener_peak", "channels", "samplerate",
                "title", "artist", "server_name", "stream_start_iso8601", "server_type")})
            break
    return info


def upstream(path):
    return build_opener(ProxyHandler({})).open(ICECAST + path, timeout=4)


class Monitor(BaseHTTPRequestHandler):
    def headers_for(self, mime, size=None):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        if size is not None:
            self.send_header("Content-Length", str(size))
        self.end_headers()

    def do_GET(self):
        if self.headers.get("Host") != f"{HOST}:{self.server.server_port}" or self.headers.get("Sec-Fetch-Site") == "cross-site":
            self.send_error(403)
            return
        path = self.path.partition("?")[0]
        if path == MOUNT:
            try:
                stream = upstream(MOUNT)
            except OSError:
                self.send_error(503)
                return
            with stream:
                self.headers_for("audio/mpeg")
                try:
                    while chunk := stream.read(4096):
                        self.wfile.write(chunk)
                except OSError:
                    pass
            return
        if path == "/api/status":
            try:
                with upstream("/status-json.xsl") as response:
                    data = snapshot(json.loads(response.read(262144)))
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                data = {"online": False, "live": False}
            body, mime = json.dumps(data).encode(), "application/json"
        elif path in FILES:
            name, mime = FILES[path]
            body = (ROOT / name).read_bytes()
        else:
            self.send_error(404)
            return
        self.headers_for(mime, len(body))
        self.wfile.write(body)


if __name__ == "__main__":
    with ThreadingHTTPServer((HOST, PORT), Monitor) as server:
        print(f"MusiCX: http://{HOST}:{PORT}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
