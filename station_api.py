"""Single-station API. Only bind on the private Compose network."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import threading
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from build_info import metadata
from local_playout import LocalPlayout, identifier, utc_ms

MAX = 64 * 1024 * 1024
DIGEST = r"[a-f0-9]{64}"
ID = r"[A-Za-z0-9_.-]{1,128}"
ROUTES = [
    ("GET", "/v1/status", "public", "Status"),
    ("POST", "/v1/uploads/{sha256}", "worker", "Upload"),
    ("PUT", "/v1/tracks/{track_id}", "worker", "Track"),
    ("PUT", "/v1/media/{sha256}", "worker", "Audio"),
    ("GET", "/v1/media/{sha256}", "sender", "Audio"),
    ("PUT", "/v1/stations/{station_id}/plans/latest", "admin", "Plan"),
    ("GET", "/v1/stations/{station_id}/plans/latest", "sender", "Plan"),
    ("POST", "/v1/stations/{station_id}/events", "sender", "Event"),
    ("GET", "/v1/stations/{station_id}/events", "admin", "History"),
]


def encode(value):
    return json.dumps(value, allow_nan=False, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Core:
    def __init__(self, root, station, keys):
        self.radio = LocalPlayout(root, station)
        self.station = station
        self.root = Path(root)
        self.keys = keys
        self.lock = threading.Lock()
        self.build = metadata()["label"]
        if (set(keys) != {"worker","sender","admin"} or len(set(keys.values())) != 3
                or any(not re.fullmatch("[0-9a-f]{48}", k) for k in keys.values())):
            raise ValueError("three distinct keys required")
        with closing(self.db()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS tracks(id TEXT PRIMARY KEY, data BLOB);
                CREATE TABLE IF NOT EXISTS analyses(track TEXT, version TEXT, data BLOB,
                    PRIMARY KEY(track,version));
                CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, data BLOB);
            """)

    def db(self):
        return sqlite3.connect(self.root/"core.sqlite", isolation_level=None)

    def route(self, verb, path, auth):
        for method, template, role, kind in ROUTES:
            pattern = template.replace("{station_id}", re.escape(self.station))
            pattern = pattern.replace("{track_id}", ID).replace("{sha256}", DIGEST)
            if method == verb and re.fullmatch(pattern, path):
                if role != "public" and not hmac.compare_digest(auth.encode(), ("Bearer "+self.keys[role]).encode()):
                    raise PermissionError()
                return kind
        raise FileNotFoundError()

    def dispatch(self, verb, path, auth="", data=b""):
        try:
            kind = self.route(verb, path, auth)
            if kind == "Status":
                return 200, encode(dict(api=1, build=self.build))
            if len(data) > (MAX if kind == "Audio" else 4*1024*1024):
                return 413, b"{}"
            with self.lock:
                return self.process(kind, verb, path.split("/")[-1], data)
        except PermissionError:
            return 403, b"{}"
        except FileNotFoundError:
            return 404, b"{}"
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError, AttributeError):
            return 400, b"{}"
        except (OSError, sqlite3.Error, subprocess.SubprocessError):
            return 503, b"{}"

    def process(self, kind, verb, key, data):
        if kind == "Audio":
            file = self.root/(key+".mp3")
            if verb == "GET":
                plan = self.radio.state["pending"]
                if not plan or not any(e["sha256"] == key for e in plan["events"]):
                    raise FileNotFoundError()
                self.radio.duration(key)
                return 200, file.read_bytes()
            if digest(data) != key or not data:
                raise ValueError()
            if not file.exists():
                atomic_bytes(file, data)
                try:
                    self.radio.duration(key)
                except Exception:
                    file.unlink(missing_ok=True)
                    raise
            return 200, encode({"duration_ms":self.radio.duration(key)})
        obj = json.loads(data) if verb != "GET" else {}
        if not isinstance(obj, dict):
            raise ValueError()
        if kind == "Upload":
            from transfer import receive
            return receive(self, key, obj)
        if kind == "Plan":
            if verb == "GET":
                p = self.radio.state["pending"]
                if not p:
                    raise FileNotFoundError()
                return 200, encode(p["plan"])
            if any(not isinstance(e,dict) or e.get("overlap_next_ms",0)>15000
                   or any(not isinstance(e.get(k,""),str) or len(e.get(k,""))>120 for k in ("title","artist"))
                   for e in obj["entries"]):
                raise ValueError()
            try:
                changed = self.radio.submit(obj)
            except ValueError as exc:
                if "stale" in str(exc):
                    return 409, b"{}"
                raise
            return 200, encode({"changed":changed})
        with closing(self.db()) as db:
            if kind == "Track":
                sha = obj["sha256"]
                if (not isinstance(sha,str) or not re.fullmatch(DIGEST,sha)
                        or obj.get("track_id",key)!=key or obj.get("schema_version")!="0.1"
                        or type(obj["duration_ms"]) is not int or obj["duration_ms"]<=0):
                    raise ValueError()
                for cue in obj.get("cues",[]):
                    if not 0<=cue["pos_ms"]<obj["duration_ms"]:
                        raise ValueError()
                analysis = obj.pop("analysis", None)
                if analysis is not None:
                    if (not isinstance(analysis,dict) or analysis.get("version") != "audio-1"
                            or key != sha[:24] or self.radio.duration(sha) != obj["duration_ms"]
                            or set(analysis) != {"version","bpm","intro","outro","phase_in","phase_out"}
                            or any(type(analysis[k]) not in (float,int) for k in analysis if k!="version")
                            or not 40<=analysis["bpm"]<=300
                            or not 0<=analysis["intro"]<=analysis["outro"]<=obj["duration_ms"]/1000+1
                            or not all(0<=analysis[k]<=1.5 for k in ("phase_in","phase_out"))):
                        raise ValueError("invalid analysis")
                    prior = db.execute("SELECT data FROM analyses WHERE track=? AND version=?",
                                       (key,analysis["version"])).fetchone()
                    if prior and json.loads(prior[0])!=analysis:
                        return 409,b"{}"
                old = db.execute("SELECT data FROM tracks WHERE id=?", (key,)).fetchone()
                if old and json.loads(old[0]) != obj:
                    return 409, b"{}"
                db.execute("INSERT OR IGNORE INTO tracks VALUES (?,?)",(key,encode(obj)))
                if analysis is not None:
                    db.execute("INSERT OR IGNORE INTO analyses VALUES (?,?,?)",
                               (key,analysis["version"],encode(analysis)))
                return 200, encode({"upload":not (self.root/(sha+".mp3")).is_file()})
            if kind == "History":
                return 200, encode([json.loads(r[0]) for r in db.execute(
                    "SELECT data FROM events ORDER BY rowid DESC LIMIT 100")])
            eid = identifier(obj["event_id"])
            utc_ms(obj["occurred_at"])
            if (obj["type"] not in ("ready","activated","rejected","started","finished","skipped","fallback","recovered")
                    or type(obj["revision"]) is not int or obj["revision"]<0):
                raise ValueError()
            cur = db.execute("INSERT OR IGNORE INTO events VALUES (?,?)",(eid,encode(obj)))
            if not cur.rowcount and json.loads(db.execute("SELECT data FROM events WHERE id=?",(eid,)).fetchone()[0])!=obj:
                return 409,b"{}"
            return 200,encode({"accepted":bool(cur.rowcount)})


def atomic_bytes(path, data):
    import tempfile
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(data)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


class API(BaseHTTPRequestHandler):
    def request_api(self):
        core = self.server.core
        auth = self.headers.get("Authorization","")
        self.connection.settimeout(30)
        try:
            kind = core.route(self.command,self.path,auth)
            size = int(self.headers.get("Content-Length","0"))
            limit = 0 if self.command=="GET" else MAX if kind=="Audio" else 4*1024*1024
            if not 0<=size<=limit or self.headers.get("Transfer-Encoding"):
                return self.send_error(413)
            data = self.rfile.read(size)
            if len(data)!=size:
                return self.send_error(400)
            code, body = core.dispatch(self.command,self.path,auth,data)
        except PermissionError:
            return self.send_error(403)
        except FileNotFoundError:
            return self.send_error(404)
        except (ValueError,OSError):
            return self.send_error(400)
        self.send_response(code)
        self.send_header("Content-Type","audio/mpeg" if code==200 and kind=="Audio" and self.command=="GET" else "application/json")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = do_PUT = request_api


if __name__ == "__main__":
    service = Core("/data",os.environ["MXT_STATION"],
                   {r:os.environ["MXT_"+r.upper()] for r in ("worker","admin","sender")})
    with ThreadingHTTPServer(("0.0.0.0",8080),API) as http:
        http.core = service
        http.serve_forever()
