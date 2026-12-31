"""MusiCX monitor for the local Docker pilot."""
import musicx_launcher as launcher
import channel_control
import relay_sources
import json
import build_info
import station_read
from station_read import upstream, snapshot, MOUNT, ICECAST
import ssl
import sqlite3
from contextlib import closing
import threading
import time
import rolling
import telemetry
import re
import music_library as library
import lyrics
import mp3_import as inbox
import audio_analysis
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HOST = "127.0.0.1"
PORT = 18081
ROOT = Path(__file__).resolve().parent
FILES = {"/library.js": ("dashboard/library.js", "text/javascript"),
         "/monitor.js": ("dashboard/monitor.js", "text/javascript"),
         "/monitor.css": ("dashboard/monitor.css", "text/css"),
         "/library.css": ("dashboard/library.css", "text/css"),
         "/": ("dashboard/index.html", "text/html; charset=utf-8"),
         "/ui.css": ("dashboard/ui.css", "text/css"),
         "/ui.js": ("dashboard/ui.js", "text/javascript"),
         "/SpaceGrotesk.ttf": ("site/SpaceGrotesk.ttf", "font/ttf"),
         "/symbol.jpg": ("site/symbol.jpg", "image/jpeg")}


def secure(handler):
    return bool(getattr(type(handler),"tls_host",None)) and isinstance(handler.connection,ssl.SSLSocket)


def local_or_tls(handler):
    return handler.client_address[0] == HOST or secure(handler)


def request_host(handler):
    if secure(handler):
        return handler.tls_host
    return getattr(type(handler), "monitor_host", f"{HOST}:{handler.server.server_port}")


def request_origin(handler):
    return ("https://" if secure(handler) else "http://")+request_host(handler)


def set_catalog():
    catalog = library.load()
    result = library.public_catalog(catalog)
    if not any(not t.get("ms") for t in catalog["tracks"]):
        return result
    try:
        times = {t["id"]: t for t in json.loads(rolling.TIMINGS.read_bytes())}
    except (OSError, ValueError, TypeError, KeyError):
        return result
    for track, row in zip(catalog["tracks"],result["tracks"]):
        timing = times.get(track["id"])
        if (not row["ms"] and timing and type(timing.get("ms")) is int and timing["ms"]>0
                and timing.get("size")==track["size"] and timing.get("stamp")==track["stamp"]):
            row["ms"] = timing["ms"]
    return result


def probe_pair(ids):
    import smartmix
    tracks = {t["id"]: t for t in json.loads(rolling.TIMINGS.read_text(encoding="utf8")) if t["id"] in ids}
    cache = json.loads(smartmix.CACHE.read_text()) if smartmix.CACHE.exists() else {}
    pair = []
    for uid in ids:
        track = tracks[uid]
        fields = ("id", "title", "artist", "ms", "bpm", "key", "outro_ms", "grid")
        public = {key: track.get(key) for key in fields}
        analysis = cache.get(uid, {})
        if analysis.get("stamp") == track["stamp"] and analysis.get("size") == track["size"]:
            public["analysis"] = {k: analysis.get(k) for k in ("seconds", "bpm", "intro", "outro", "in", "out", "studio")}
        pair.append(public)
    return pair


def probe_status():
    import stream_probe
    try:
        active = launcher.probe_running()
        latest = stream_probe.latest_series()
    except (OSError, ValueError, RecursionError):
        return dict(state="invalid")
    if active:
        return dict(state="running" if latest else "waiting")
    if not latest:
        return dict(state="empty")
    _, seen, target, source = latest
    if target and seen >= target:
        return dict(state="complete")
    if not target and seen >= 10:
        return dict(state="idle")
    try:
        with upstream("/status-json.xsl") as response:
            sources = json.loads(response.read(262144))["icestats"].get("source") or []
        if isinstance(sources, dict):
            sources = [sources]
        current = next((s.get("stream_start_iso8601") for s in sources
                        if urlsplit(s.get("listenurl") or "").path == MOUNT), None)
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return dict(state="unavailable")
    if current != source:
        return dict(state="changed" if current else "unavailable")
    return dict(state="paused", next=seen+1, goal=target or 10)


REASONS = ("sync", "bass", "vocals", "early", "late", "level", "selection")


shadow_lock = threading.Lock()


class MonitorPlayback:
    """One local dashboard listener. Other radio clients and probes stay independent."""
    def __init__(self):
        self.changed = threading.Condition()
        self.owner = self.pending = None
        self.expires = 0

    def command(self, action, token):
        with self.changed:
            if time.monotonic() >= self.expires:
                self.owner = None
            if action == "release":
                if self.owner == token:
                    self.owner = None
                if self.pending == token:
                    self.pending = None
                self.changed.notify_all()
                return False
            if action == "watch":
                if self.owner != token:
                    return False
                self.expires = time.monotonic()+45
                self.changed.wait_for(lambda: self.owner != token or self.pending is not None, timeout=15)
                return self.owner == token and self.pending is None
            if self.pending:
                return False
            if self.owner and self.owner != token:
                if action != "take":
                    return False
                self.pending = token
                self.changed.notify_all()
                self.changed.wait_for(lambda: not self.owner or self.pending != token, timeout=4)
                if self.pending != token:
                    return False
                self.pending = None
                if self.owner:
                    return False
            self.owner = token
            self.expires = time.monotonic()+45
            return True


playback = MonitorPlayback()


def mix_policy(entry=None):
    """Pilot only. Liquidsoap continues using the current on-air plan."""
    with telemetry.database() as db:
        if entry is not None:
            if entry not in ({"mode": "classic"}, {"mode": "adaptive"}, {"mode": "prefer"}):
                raise ValueError()
            db.execute("INSERT OR REPLACE INTO settings VALUES('mix_policy',?)", (entry["mode"],))
        row = db.execute("SELECT value FROM settings WHERE name='mix_policy'").fetchone()
        return {"mode": row[0] if row and row[0] in ("adaptive","prefer") else "classic"}


def review_probe(key, probe):
    """Keep only bounded measurement fields for the matching preview variant."""
    import smartmix
    if not isinstance(probe, dict):
        raise ValueError()
    parts = key.split(":")
    mode, number, ms = (probe.get(k) for k in ("mode", "number", "ms"))
    pair = probe.get("transition")
    if (mode not in ("none", "swap", "blend") or parts[7] != mode
            or parts[6] != ("fade" if mode == "none" else "bass")
            or type(number) is not int or not 1 <= number <= 100
            or not isinstance(pair, list) or len(pair) != 5 or pair[:2] != [parts[1], parts[3]]
            or any(type(x) not in (int, float) or not 0 <= x <= 86400 for x in pair[2:])
            or not 1 <= pair[4] <= min(16.001, pair[2])
            or pair[2:] != list(map(float, parts[16:19]))
            or (ms is not None and (type(ms) not in (float, int) or not -3600000 <= ms <= 3600000))):
        raise ValueError()
    phase = smartmix.probe_phase(probe.get("phase")) if mode != "none" else None
    return dict(number=number, mode=mode, ms=ms, phase=phase,
                approximate=mode != "none" and not key.endswith(":sync"))


def review_summary(entry=None):
    """One studio opinion per ordered pair, cue settings and preview effect."""
    path = rolling.STATE.with_name("studio-reviews.sqlite3")
    snapshot = None
    if entry is not None:
        if not isinstance(entry, dict):
            raise ValueError()
        key, vote, reasons = (entry.get(k) for k in ("key", "vote", "reasons"))
        stamp = None
        if isinstance(key, str) and ":probe:" in key:
            key, stamp = key.rsplit(":probe:", 1)
            if not re.fullmatch("[0-9]{1,24}", stamp):
                raise ValueError()
        if (not isinstance(key, str) or len(key)>420 or not re.fullmatch(
                r"musicx\.mix\.v1:[a-f0-9]{1,24}:\d+:[a-f0-9]{1,24}:\d+:vote:"
                r"(fade|bass|up|down|echo):(none|cross|in|out|swap|blend|manual)"
                r"(:-?\d+(\.\d+)?(e[+-]?\d+)?){11}(:sync)?", key)
                or vote not in ("likeMix", "dislikeMix") or not isinstance(reasons,list)
                or not all(r in REASONS for r in reasons) or len(set(reasons))!=len(reasons)
                or (vote=="likeMix" and reasons)):
            raise ValueError()
        if stamp:
            snapshot = review_probe(key, entry.get("probe"))
            key = "probe:" + stamp
        elif entry.get("probe") is not None:
            raise ValueError()
    elif not path.exists():
        return dict(good=0, bad=0, reasons={})
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS reviews (variant TEXT PRIMARY KEY, vote TEXT, reasons TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS review_probes (variant TEXT PRIMARY KEY, snapshot TEXT)")
        if entry is not None:
            db.execute("INSERT OR REPLACE INTO reviews VALUES (?, ?, ?)", (key,vote,",".join(reasons)))
            if snapshot:
                db.execute("INSERT OR REPLACE INTO review_probes VALUES (?, ?)", (key,json.dumps(snapshot)))
        good = bad = 0
        counts = {}
        for vote, reasons in db.execute("SELECT vote, reasons FROM reviews"):
            if vote=="likeMix":
                good += 1
            else:
                bad += 1
                for name in reasons.split(","):
                    if name in REASONS:
                        counts[name] = counts.get(name,0)+1
        result = dict(good=good, bad=bad, reasons=counts)
        probes = [dict(json.loads(data), vote=opinion, reasons=issues.split(",") if issues else [])
                  for data, opinion, issues in db.execute(
                      "SELECT p.snapshot,r.vote,r.reasons FROM review_probes p JOIN reviews r "
                      "ON p.variant=r.variant ORDER BY p.rowid DESC LIMIT 20")]
        if probes:
            result["probes"] = probes
        return result


def dashboard_restart_blocker():
    if channel_control.status().get("status") in ("starting", "live", "stopping"):
        return "Der Testsender ist aktiv. Warte mit dem Neustart bis zum Ende des Tests."
    if launcher.running("adaptive") or launcher.running("manual-adaptive"):
        return "Die adaptive Engine läuft. Starte das Dashboard erst in einer Sendepause neu."
    return ""


class Monitor(BaseHTTPRequestHandler):
    def preview_root(self):
        return ROOT / 'Jingles' if self.client_address[0] == HOST else None

    def headers_for(self, mime, size=None, mix_info=None):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        if mix_info:
            self.send_header("X-MusiCX-Mix", json.dumps(mix_info, ensure_ascii=True))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        if size is not None:
            self.send_header("Content-Length", str(size))
        self.end_headers()

    serve_track = station_read.serve_track

    def upload_mp3(self, host):
        self.close_connection = True
        if (not local_or_tls(self) or self.headers.get("Host") != host
                or self.headers.get("Origin") != request_origin(self) or self.headers.get("X-MusiCX") != "import"
                or self.headers.get("Sec-Fetch-Site") == "cross-site"):
            self.send_error(403)
            return
        if self.headers.get_content_type() not in ("audio/mpeg","application/zip"):
            self.send_error(415)
            return
        sizes = self.headers.get_all("Content-Length", [])
        if len(sizes)!=1 or not re.fullmatch("[0-9]{1,10}",sizes[0]) or "Transfer-Encoding" in self.headers:
            self.send_error(400)
            return
        size = int(sizes[0])
        if not 0 < size <= inbox.LIMIT:
            self.send_error(413)
            return
        if not inbox.writer.acquire(blocking=False):
            self.send_error(429)
            return
        error = None
        try:
            self.connection.settimeout(30)
            receive = inbox.receive_zip if self.headers.get_content_type()=="application/zip" else inbox.receive
            body = json.dumps(receive(self.rfile, size)).encode()
        except inbox.Duplicate:
            error = 409
        except (ValueError, IndexError):
            error = 422
        except (OSError, KeyError):
            error = 503
        finally:
            inbox.writer.release()
        if error:
            self.send_error(error)
            return
        self.headers_for("application/json", len(body))
        self.wfile.write(body)

    def do_POST(self):
        host = request_host(self)
        if self.path == "/api/queue":
            if (not local_or_tls(self) or self.headers.get("Host") != host
                    or self.headers.get("Origin") != request_origin(self) or self.headers.get("X-MusiCX") != "queue"
                    or self.headers.get_content_type() != "application/json" or self.headers.get("Transfer-Encoding")):
                self.send_error(403)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 4096:
                    raise ValueError()
                edit = json.loads(self.rfile.read(length))
                count = rolling.reorder(edit, live_info)
            except RuntimeError:
                self.send_error(409)
                return
            except (ValueError, TypeError, RecursionError):
                self.send_error(422)
                return
            except (KeyError, OSError, sqlite3.Error):
                self.send_error(503)
                return
            body = json.dumps({"tracks":count}).encode()
            self.headers_for("application/json",len(body))
            self.wfile.write(body)
            return
        analysis = re.fullmatch(r"/api/library/analyse/(catalog|import)/([a-f0-9]{24})",self.path)
        if analysis:
            import subprocess
            if (not local_or_tls(self) or self.headers.get("Host")!=host
                    or self.headers.get("Origin")!=request_origin(self) or self.headers.get("X-MusiCX")!="analyse"):
                self.send_error(403)
                return
            if not audio_analysis.worker.acquire(blocking=False):
                self.send_error(429)
                return
            error = None
            try:
                result = inbox.analyse_track(analysis[2],analysis[1]=="import")
                body = json.dumps(result,allow_nan=False).encode()
            except (ValueError, StopIteration, IndexError, subprocess.SubprocessError):
                error = 422
            except (OSError, KeyError, sqlite3.Error):
                error = 503
            finally:
                audio_analysis.worker.release()
            if error:
                self.send_error(error)
                return
            self.headers_for("application/json",len(body))
            self.wfile.write(body)
            return
        if self.path == "/api/imports":
            self.upload_mp3(host)
            return
        monitor = re.fullmatch(r"/api/playback/(claim|take|watch|release)", self.path)
        if monitor:
            token = self.headers.get("X-MusiCX-Player","")
            if (self.headers.get("Host") != host or self.headers.get("Origin") != request_origin(self)
                    or not local_or_tls(self) or not re.fullmatch("[a-f0-9-]{36}",token)):
                self.send_error(403)
                return
            body = json.dumps(playback.command(monitor[1],token)).encode()
            self.headers_for("application/json",len(body))
            self.wfile.write(body)
            return
        action = re.fullmatch(r"/api/test-channel/(start|recover|stop|like|dislike|a|b)", self.path)
        if action:
            import subprocess
            if (self.headers.get("Host") != host or self.headers.get("Origin") != request_origin(self)
                    or self.headers.get("X-MusiCX") != "test-channel" or not local_or_tls(self)):
                self.send_error(403)
                return
            key = action[1]
            stamp = self.headers.get("X-Mix-ID","")
            mime = "application/json"
            try:
                if key in ("start","recover","stop"):
                    body = json.dumps(channel_control.control(key)).encode()
                elif key in ("like","dislike"):
                    plan = channel_control.status().get("comparison")
                    if not plan or plan["stamp"]!=stamp:
                        raise ValueError()
                    channel_control.log(dict(event="vote",stamp=stamp,value=key))
                    body = b"{}"
                else:
                    body = channel_control.compare(key,stamp)
                    mime = "audio/mpeg"
            except (KeyError,ValueError,OSError,subprocess.SubprocessError):
                self.send_error(409)
                return
            self.headers_for(mime,len(body))
            self.wfile.write(body)
            return
        if self.path == "/api/shadow-mix":
            import shadow_mix
            import subprocess
            if (self.headers.get("Host") != host or self.headers.get("Origin") != request_origin(self)
                    or self.headers.get("X-MusiCX") != "shadow" or not local_or_tls(self)):
                self.send_error(403)
                return
            if not shadow_lock.acquire(blocking=False):
                self.send_error(409)
                return
            try:
                info = live_info()
                detail, audio = shadow_mix.render(info, mix_policy()["mode"])
                detail["titles"] = [t["title"][:90] for t in (info["current"],info["queue"][0])]
            except (OSError, ValueError, TypeError, KeyError, IndexError, sqlite3.Error, subprocess.SubprocessError):
                self.send_error(503)
                return
            finally:
                shadow_lock.release()
            self.headers_for("audio/mpeg", len(audio), detail)
            self.wfile.write(audio)
            return
        restart = re.fullmatch(r"/api/services/(dashboard|player)/restart", self.path)
        resume = self.path == "/api/probes/resume"
        if restart or resume:
            if (self.headers.get("Host") != host or self.headers.get("Origin") != request_origin(self)
                    or self.headers.get("X-MusiCX") != ("resume" if resume else "restart") or not local_or_tls(self)):
                self.send_error(403)
                return
            try:
                if restart and restart[1] == "dashboard" and dashboard_restart_blocker():
                    self.send_error(409)
                    return
                started = launcher.resume_probe() if resume else launcher.request_restart(restart[1])
                if not started:
                    self.send_error(409)
                    return
            except (OSError, RuntimeError, ValueError, RecursionError):
                self.send_error(503)
                return
            self.headers_for("application/json", 2)
            self.wfile.write(b"{}")
            return
        if self.path in ("/api/reviews", "/api/traffic", "/api/mix-policy"):
            policy = self.path == "/api/mix-policy"
            traffic = self.path == "/api/traffic"
            if (self.headers.get("Host") != host or self.headers.get("Origin") != request_origin(self)
                    or self.headers.get("X-MusiCX") != ("mix-policy" if policy else "traffic" if traffic else "review")
                    or self.headers.get_content_type()!="application/json"):
                self.send_error(403)
                return
            try:
                size = int(self.headers.get("Content-Length","0"))
                if not 0<size<=1024:
                    raise ValueError()
                entry = json.loads(self.rfile.read(size))
                if not isinstance(entry, dict):
                    raise ValueError()
                if policy:
                    body = json.dumps(mix_policy(entry)).encode()
                elif traffic:
                    with telemetry.database() as db:
                        body = json.dumps(telemetry.preferences(db, entry)).encode()
                else:
                    body = json.dumps(review_summary(entry)).encode()
            except (ValueError, TypeError):
                self.send_error(400)
                return
            except (OSError, sqlite3.Error):
                self.send_error(503)
                return
            self.headers_for("application/json",len(body))
            self.wfile.write(body)
            return
        if (self.headers.get("Host") != host or self.headers.get("Origin") != request_origin(self)
                or self.headers.get("X-MusiCX") != "profile"):
            self.send_error(403)
            return
        match = re.fullmatch(r"/api/profile/(auto|day|soft|club)", self.path)
        if not match:
            self.send_error(404)
            return
        try:
            info = live_info()
            if "radio" not in info or not rolling.launch(info["current"]["id"], match[1], "mix" in info):
                self.send_error(409)
                return
            self.headers_for("application/json", 2)
            self.wfile.write(b"{}")
        except (OSError, ValueError, KeyError):
            self.send_error(503)

    def do_GET(self):
        if self.headers.get("Host") != request_host(self) or self.headers.get("Sec-Fetch-Site") == "cross-site":
            self.send_error(403)
            return
        path = self.path.partition("?")[0]
        if path == "/api/studio-jingles" or path.startswith("/api/studio-jingles/"):
            import adhoc
            root = self.preview_root()
            if not root or not local_or_tls(self):
                return self.send_error(404)
            if path == "/api/studio-jingles":
                return adhoc.preview_list(self,root)
            clip = re.fullmatch(r"/api/studio-jingles/(default|[a-f0-9]{64})/(intro|outro)\.wav",path)
            if not clip:
                return self.send_error(404)
            return adhoc.listen(self,*clip.groups(),root=root)
        quality = re.fullmatch(r"/api/library/([a-f0-9]{24})/quality", path)
        if path == "/api/library/quality" or quality:
            if not inbox.reader.acquire(blocking=False):
                self.send_error(429)
                return
            error = None
            try:
                ids = [quality[1]] if quality else self.path.partition("?ids=")[2].split(",")
                results = inbox.check_batch(ids)
                body = json.dumps(results[ids[0]] if quality else results).encode()
            except ValueError:
                error = 400
            except (OSError, sqlite3.Error, KeyError):
                error = 503
            finally:
                inbox.reader.release()
            if error:
                self.send_error(error)
                return
            self.headers_for("application/json", len(body))
            self.wfile.write(body)
            return
        if path == "/api/imports":
            try:
                body = json.dumps(inbox.listing()).encode()
            except (OSError, StopIteration, ValueError, IndexError, KeyError, sqlite3.Error):
                self.send_error(422)
                return
            self.headers_for("application/json", len(body))
            self.wfile.write(body)
            return
        listener = re.fullmatch(r"listen=([a-f0-9-]{36})",self.path.partition("?")[2])
        if path == "/musicx-test.mp3":
            channel_control.listen(self,listener[1] if listener else "")
            return
        if path == "/api/test-channel":
            body = json.dumps(channel_control.status()).encode()
            self.headers_for("application/json",len(body))
            self.wfile.write(body)
            return
        if path == "/api/probes/status":
            body = json.dumps(probe_status()).encode()
            self.headers_for("application/json", len(body))
            self.wfile.write(body)
            return
        if path == "/api/services":
            body = json.dumps(dict(launcher.service_status(),
                                   dashboardBlock=dashboard_restart_blocker())).encode()
            self.headers_for("application/json", len(body))
            self.wfile.write(body)
            return
        match = re.fullmatch(r"/api/(cover|audio|lyrics)/([a-f0-9]{24})", path)
        if match:
            self.serve_track(*match.groups())
            return
        if path == MOUNT:
            try:
                stream = upstream(MOUNT)
            except OSError:
                self.send_error(503)
                return
            with stream, telemetry.connection(probe=True) as heartbeat:
                self.headers_for("audio/mpeg")
                try:
                    while chunk := stream.read(4096):
                        self.wfile.write(chunk)
                        heartbeat()
                except OSError:
                    pass
            return
        probe = re.fullmatch(r"/api/probes/([a-f0-9]{24})/([a-f0-9]{24})", path)
        if path == "/api/probes" or probe:
            import smartmix
            try:
                result = probe_pair(probe.groups()) if probe else smartmix.probe_history()
                body, mime = json.dumps(result, allow_nan=False).encode(), "application/json"
            except (ValueError, KeyError, OSError, TypeError):
                self.send_error(404)
                return
        elif path == "/api/mix-policy":
            try:
                body, mime = json.dumps(mix_policy()).encode(), "application/json"
            except (OSError, sqlite3.Error):
                self.send_error(503)
                return
        elif path == "/api/reviews":
            try:
                body, mime = json.dumps(review_summary()).encode(), "application/json"
            except (OSError, sqlite3.Error):
                self.send_error(503)
                return
        elif path == "/api/relay-sources":
            try:
                body,mime = json.dumps(relay_sources.approved()).encode(),"application/json"
            except (OSError,ValueError,RecursionError):
                self.send_error(503)
                return
        elif path == "/api/library":
            try:
                if self.path.endswith("?sets=1"):
                    data = set_catalog()
                elif self.path.endswith("?quality=1"):
                    data = inbox.quality_catalog()
                else:
                    data = library.public_catalog(library.load())
                body = json.dumps(data).encode()
                mime = "application/json"
            except (ValueError, KeyError, OSError):
                self.send_error(503)
                return
        elif path == "/api/monitor":
            hours = {"hours=24": 24, "hours=48": 48, "hours=168": 168}.get(self.path.partition("?")[2], 1)
            try:
                import channel_report
                data = telemetry.history(hours)
                import live_check
                try:
                    data["liveCheck"] = live_check.latest()
                except (OSError, ValueError, TypeError):
                    data["liveCheck"] = {"state":"unavailable"}
                try:
                    data["testChannel"] = channel_report.report(channel_control.history,hours)
                    data["testChannel"]["status"] = channel_control.status()["status"]
                    data["testChannel"]["logError"] = channel_control.status().get("logError",False)
                except (OSError,ValueError,KeyError,TypeError):
                    data["testChannel"] = None
                body, mime = json.dumps(data).encode(), "application/json"
            except (OSError, sqlite3.Error, ValueError):
                self.send_error(503)
                return
        elif path == "/api/status":
            try:
                with upstream("/status-json.xsl") as response:
                    data = snapshot(json.loads(response.read(262144)))
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                data = {"online": False, "live": False}
            data["adaptiveReady"] = True
            channel = channel_control.status()
            if channel["status"]=="live" and channel.get("plan"):
                plan = channel["plan"]
                data["testPair"] = dict(titles=plan["titles"], ids=plan["ids"],stage=channel.get("stage"))
                if listener:
                    data["listenerClock"] = channel_control.listener_clock(listener[1])
                if data.get("adaptive") and data.get("current"):
                    windows = channel_control.listener_clock("")["windows"]
                    for window in reversed(windows):
                        if window["tracks"][0]["id"] == data["current"]["id"]:
                            actual = window["plan"]
                            samples = [abs(x) for x in actual.get("measured", []) if x is not None]
                            data["engineWindow"] = window
                            data["queue"] = window["tracks"][1:]
                            data["mix"] = dict(data.get("mix") or {}, pair=dict(actual,
                                beats=max(0, len(actual.get("barTimes", []))-1)*4,
                                drift=max(samples, default=None)), reason=actual["reason"],
                                analysis=window["analysis"][0], nextAnalysis=window["analysis"][1])
                            break
            body, mime = json.dumps(data).encode(), "application/json"
        elif path in FILES:
            name, mime = FILES[path]
            body = (ROOT / name).read_bytes()
            if path == "/":
                body = build_info.render(body.decode("utf8")).encode("utf8")
        else:
            self.send_error(404)
            return
        self.headers_for(mime, len(body))
        self.wfile.write(body)


def live_info():
    with upstream("/status-json.xsl") as response:
        return snapshot(json.loads(response.read(262144)))


def monitor():
    threading.Thread(target=telemetry.monitor, args=(upstream,), daemon=True).start()
    while True:
        try:
            info = live_info()
            if info.get("radio", {}).get("index"):
                rolling.launch(info["current"]["id"], smart="mix" in info)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        time.sleep(20)


if __name__ == "__main__":
    from musicx_launcher import serve
    with ThreadingHTTPServer((HOST, PORT), Monitor) as server:
        threading.Thread(target=monitor, daemon=True).start()
        print(f"MusiCX: http://{HOST}:{PORT}/", flush=True)
        serve(server, "dashboard")
