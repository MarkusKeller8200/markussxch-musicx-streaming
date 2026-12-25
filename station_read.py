"""Read-only pilot contracts shared by the dashboard, probes and player."""
import json
import os
from html import unescape
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import build_opener, ProxyHandler

import lyrics
import mp3_import as inbox
import music_library as library
import rolling

PORT = 18081
ICECAST = os.getenv("MXT_ICECAST", "http://127.0.0.1:18000")
MOUNT = "/musicx.mp3"


def upstream(path):
    return build_opener(ProxyHandler({})).open(ICECAST + path, timeout=4)


def installed_services():
    if not os.getenv("MXT_STATUS"):
        return {}
    try:
        data = json.loads(Path(os.environ["MXT_STATUS"]).read_bytes())
        import time
        remaining = max(0, data.get("reserve_ms",0)-max(0, int(time.time()*1000)-data.get("started_ms",0)))
        try:
            sample = json.loads(Path(os.environ["MXT_STATUS"]).with_name("mix-time.json").read_bytes())
            mix = dict(mix_ms=sample["mix_ms"],at_ms=sample["at_ms"])
        except (OSError,ValueError,TypeError,KeyError):
            mix = None
        return dict(last_mix=mix,reserve_ms=remaining,free_percent=data.get("free_percent"),
                    mode=data.get("type"),revision=data.get("revision"),
                    core=data.get("core"), sender=data["build"], next_at=data["next_at"],
                    title=data.get("title"), artist=data.get("artist"))
    except (ValueError, OSError, KeyError, TypeError):
        return {}


def sender_active():
    path = os.getenv("MXT_STATUS")
    if not path or os.name!="posix":
        return None
    import fcntl
    try:
        with Path(path).with_name("source.lock").open("rb") as stream:
            try:
                fcntl.flock(stream,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except BlockingIOError:
                return True
            return False
    except OSError:
        return None


def snapshot(payload):
    stats = payload["icestats"]
    sources = stats.get("source") or []
    if isinstance(sources, dict):
        sources = [sources]
    info = {"online": True, "live": False, "server": stats.get("server_id")}
    mounts = {urlsplit(s.get("listenurl") or "").path: s for s in sources}
    # A configured fallback mount can still be listed after the source exits.
    # Trust the local sender lifetime over a stale primary mount in Compose.
    active = sender_active()
    primary = mounts.get(MOUNT, {})
    # Icecast can retain a listener counter and URL for an absent source.
    # An unnamed live source still has stream metadata. Ignore the placeholder
    # only when a started reserve is available and no local lock says otherwise.
    reserve = mounts.get("/smart.mp3", {})
    placeholder = not any(primary.get(k) for k in (
        "stream_start_iso8601", "stream_start", "server_type", "server_name",
        "bitrate", "title", "artist", "audio_info", "samplerate", "channels"))
    if active is False or (active is None and placeholder and
                           (reserve.get("stream_start_iso8601") or reserve.get("stream_start"))):
        mounts.pop(MOUNT,None)
    for path in (MOUNT, "/smart.mp3"):
        if path in mounts:
            source = mounts[path]
            if path != MOUNT:
                info["fallback"] = True
            elif source.get("server_name") == "MusiCX Adaptive":
                info["adaptive"] = True
            info.update(live=True, **{k: source.get(k) for k in (
                "listeners", "bitrate", "listener_peak", "channels", "samplerate",
                "title", "artist", "server_name", "stream_start_iso8601", "server_type")})
            break
    smart = info.get("server_name") in ("MusiCX Smart", "MusiCX Adaptive")
    radio = smart or info.get("server_name") == "MusiCX Radio"
    if radio or info.get("server_name") == "MusiCX Auto-DJ":
        try:
            plan = rolling.load() if radio else json.loads(library.CACHE.with_name("rotation.json").read_text(encoding="utf8"))
            tracks = plan["tracks"]
            info["rotation"] = {"count": len(tracks), "ms": sum(t["ms"]-4000 for t in tracks)}
            title = unescape(info.get("title") or "").strip().casefold()
            for i, t in enumerate(tracks):
                name = t["title"].casefold()
                if name and (title == name or title.endswith(" - " + name)):
                    info["current"] = t
                    info["queue"] = [tracks[(i+j) % len(tracks)] for j in (1, 2, 3)]
                    if radio:
                        info["rotation"].update(ms=rolling.duration(tracks[i+1:]), count=len(tracks)-i-1)
                        info["radio"] = dict(rolling.status, mode=plan["mode"], index=i,
                                             preview=tracks[i:i+12])
                        if smart:
                            import smartmix
                            info["mix"],info["rotation"]["ms"] = smartmix.metrics(plan,i)
                    break
            else:
                info["rotation_error"] = "title_unmatched"
        except (OSError, ValueError, TypeError, KeyError):
            info["rotation_error"] = "rotation_unavailable"
    services = installed_services()
    if services:
        import time
        if info.get("live") and not info.get("fallback") and services["next_at"]>=time.time()*1000:
            for key in ("title","artist"):
                if isinstance(services.get(key),str) and services[key]:
                    info[key]=services[key][:120]
        info["services"] = services
    return info


def live_info():
    with upstream("/status-json.xsl") as response:
        return snapshot(json.loads(response.read(262144)))


def serve_track(self, kind, uid):
    try:
        catalog = library.load()
        track = next((t for t in catalog["tracks"] if t["id"] == uid), None)
        if track is None:
            track = inbox.find(uid)
            root = inbox.ROOT.resolve(strict=True)
        else:
            root = Path(catalog["root"]).resolve(strict=True)
        path = Path(track["path"]).resolve(strict=True)
        if not path.is_relative_to(root) or path.suffix.lower() != ".mp3":
            raise ValueError()
        stat = path.stat()
        if stat.st_size != track["size"] or stat.st_mtime_ns != track["stamp"]:
            raise ValueError()
        source = path.open("rb")
    except (StopIteration, OSError, KeyError, ValueError):
        self.send_error(404)
        return
    with source:
        if kind == "lyrics":
            body = json.dumps(lyrics.read(source)).encode()
            self.headers_for("application/json",len(body))
            self.wfile.write(body)
            return
        if kind == "cover":
            if not track["picture"]:
                self.send_error(404)
                return
            start, length, mime = track["picture"]
            self.headers_for(mime, length)
        else:
            size = track["size"]
            start, end = 0, size - 1
            spec = self.headers.get("Range")
            if spec:
                parts = re.fullmatch(r"bytes=(\d{0,18})-(\d{0,18})", spec)
                if parts and parts[1]:
                    start = int(parts[1])
                    if parts[2]:
                        end = min(int(parts[2]), end)
                elif parts and parts[2]:
                    start = max(0, size - int(parts[2]))
                else:
                    start = size
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
            length = end - start + 1
            self.send_response(206 if spec else 200)
            self.send_header("Accept-Ranges", "bytes")
            if spec:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(length))
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
        try:
            source.seek(start)
            while length > 0:
                chunk = source.read(min(length, 65536))
                if not chunk:
                    break
                self.wfile.write(chunk)
                length -= len(chunk)
        except OSError:
            pass

