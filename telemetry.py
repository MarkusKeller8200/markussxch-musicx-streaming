"""Sample local pilot telemetry independently of open browser tabs."""
import csv
import ipaddress
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import time
from contextlib import closing, contextmanager
from urllib.parse import urlsplit

import music_library

ROOT = Path(__file__).resolve().parent
DB = music_library.CACHE.with_name("monitor.sqlite3")
DAY = 86400
INTERVAL = 30


@contextmanager
def database():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB, timeout=3)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS samples(t INTEGER PRIMARY KEY, data TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS origins(id INTEGER PRIMARY KEY AUTOINCREMENT, t INTEGER, place TEXT)")
        yield db


def peer(client, headers):
    # Only for a dedicated reverse proxy that overwrites X-Real-IP.
    if client == os.getenv("MUSICX_TRUSTED_PROXY"):
        return headers.get("X-Real-IP", client)
    return client


def locate(address):
    ip = ipaddress.ip_address(address)
    if not ip.is_global or ip.is_multicast:
        return ["Lokal / privat", None, None]
    if os.getenv("MUSICX_GEO_CSV"):
        with open(os.environ["MUSICX_GEO_CSV"], encoding="utf-8-sig") as f:
            for network, name, lat, lon in csv.reader(f):
                if ip in ipaddress.ip_network(network):
                    if -90 <= float(lat) <= 90 and -180 <= float(lon) <= 180:
                        return [name[:50], round(float(lat), 1), round(float(lon), 1)]
    return ["Unbekannt", None, None]


@contextmanager
def connection(address):
    # Only grouped geographic data leaves this function.
    key = None
    try:
        try:
            point = locate(address)
        except (OSError, ValueError, csv.Error):
            point = ["Unbekannt", None, None]
        with database() as db:
            key = db.execute("INSERT INTO origins(t,place) VALUES(?,?)",
                             (int(time.time()), json.dumps(point))).lastrowid
    except (OSError, sqlite3.Error):
        pass
    seen = time.monotonic()

    def heartbeat():
        nonlocal seen
        if key is not None and time.monotonic()-seen >= 30:
            seen = time.monotonic()
            try:
                with database() as db:
                    db.execute("UPDATE origins SET t=? WHERE id=?", (int(time.time()), key))
            except (OSError, sqlite3.Error):
                pass

    try:
        yield heartbeat
    finally:
        if key is not None:
            try:
                with database() as db:
                    db.execute("DELETE FROM origins WHERE id=?", (key,))
            except (OSError, sqlite3.Error):
                pass


def host():
    usage = shutil.disk_usage(ROOT)
    result = dict(disk=usage.used, capacity=usage.total)
    if os.name == "nt":
        import ctypes as c
        memory = (c.c_ulonglong * 8)()
        memory[0] = c.sizeof(memory)
        if c.windll.kernel32.GlobalMemoryStatusEx(c.byref(memory)):
            result.update(ram=memory[1]-memory[2], memory=memory[1])
        idle, kernel, user = (c.c_ulonglong() for _ in range(3))
        if c.windll.kernel32.GetSystemTimes(c.byref(idle), c.byref(kernel), c.byref(user)):
            result["ticks"] = [idle.value, kernel.value+user.value]
    elif Path("/proc/stat").exists():
        ticks = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
        result["ticks"] = [sum(ticks[3:5]), sum(ticks)]
        mem = {line.split(":")[0]: int(line.split()[1])*1024
               for line in Path("/proc/meminfo").read_text().splitlines()}
        result.update(memory=mem["MemTotal"], ram=mem["MemTotal"]-mem["MemAvailable"])
    return result


def docker(*args):
    return subprocess.check_output(["docker", *args], stderr=subprocess.DEVNULL,
                                   timeout=5, text=True).strip()


def counters():
    ids = docker("ps", "--filter", "label=com.docker.compose.project=musicx-pilot",
                 "--filter", "label=com.docker.compose.service=icecast", "-q").split()
    if len(ids) != 1:
        return {}
    raw = docker("exec", ids[0], "cat", "/proc/net/dev")
    rows = [line.split(":")[1].split() for line in raw.splitlines()
            if ":" in line and line.split(":")[0].strip() != "lo"]
    if not rows:
        return {}
    return dict(instance=ids[0], net=[sum(int(row[i]) for row in rows) for i in (0, 8)])


def storage():
    result = {}
    try:
        ids = docker("ps", "--filter", "label=com.docker.compose.project=musicx-pilot", "-q").split()
        if ids:
            sizes = docker("inspect", "--size", "--format", "{{.Name}} {{.SizeRw}}", *ids)
            result["containers"] = {name.lstrip("/"): int(n) for name, n in
                                    (line.split() for line in sizes.splitlines())}
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    try:
        result["media"] = sum(t["size"] for t in music_library.load()["tracks"])
    except (OSError, ValueError, TypeError, KeyError):
        pass
    try:
        result["app"] = sum(p.stat().st_size for folder in ("", "dashboard", "site", "pilot")
                            for p in (ROOT / folder).glob("*") if p.is_file() and not p.is_symlink())
        result["buffer"] = sum(p.stat().st_size for prefix in ("mix-", "radio-")
                               for p in DB.parent.glob(prefix+"*/*.mp3") if not p.is_symlink())
    except OSError:
        pass
    return result


def rates(row, last):
    dt = row["time"] - last.get("time", 0)
    if not 0 < dt <= 3*INTERVAL:
        return
    if "ticks" in row and "ticks" in last:
        idle, total = (x-y for x, y in zip(row["ticks"], last["ticks"]))
        if total > 0 and 0 <= idle <= total:
            row["cpu"] = round(100*(1-idle/total), 1)
    if "net" in row and "net" in last and row["instance"] == last["instance"]:
        delta = [x-y for x, y in zip(row["net"], last["net"])]
        if min(delta) >= 0:
            row["rates"] = [round(x*8/dt/1000, 2) for x in delta]


def mounts(stats):
    sources = stats["icestats"].get("source") or []
    if isinstance(sources, dict):
        sources = [sources]
    return [dict(path=urlsplit(s.get("listenurl") or "").path, name=s.get("server_name"),
                 start=s.get("stream_start_iso8601"), listeners=s.get("listeners"),
                 peak=s.get("listener_peak"), bitrate=s.get("bitrate"),
                 title=s.get("title"), artist=s.get("artist")) for s in sources]


def collect(upstream, last):
    row = dict(time=int(time.time()), streams=None)
    try:
        with upstream("/status-json.xsl") as response:
            row["streams"] = mounts(json.loads(response.read(262144)))
    except (OSError, KeyError, ValueError, AttributeError, TypeError):
        pass
    try:
        row.update(host())
    except (OSError, ValueError, KeyError):
        pass
    try:
        row.update(counters())
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        pass
    rates(row, last)
    if row["time"]//300 != last.get("time", 0)//300:
        row["storage"] = storage()
    else:
        row["storage"] = last.get("storage", {})
    return row


def record(row):
    with database() as db:
        db.execute("INSERT OR REPLACE INTO samples VALUES(?,?)", (row["time"], json.dumps(row)))
        db.execute("DELETE FROM origins WHERE t < ?", (row["time"]-120,))
        db.execute("DELETE FROM samples WHERE t < ?", (row["time"]-7*DAY,))


def monitor(upstream):
    last = {}
    while True:
        start = time.monotonic()
        try:
            last = collect(upstream, last)
            record(last)
        except (OSError, sqlite3.Error, ValueError, TypeError):
            pass
        time.sleep(max(1, INTERVAL-(time.monotonic()-start)))


def history(hours):
    with database() as db:
        places = [json.loads(p)+[n] for p, n in db.execute(
            "SELECT place,count(*) FROM origins WHERE t >= ? GROUP BY place ORDER BY count(*) DESC",
            (int(time.time())-90,))]
        rows = [json.loads(data) for data, in db.execute(
            "SELECT data FROM samples WHERE t >= ? ORDER BY t", (int(time.time())-hours*3600,))]
    series, sessions, tracks = [], [], []
    previous = {}
    for row in rows:
        t = row["time"]
        streams = row["streams"]
        listeners = None if streams is None else sum(int(s["listeners"] or 0) for s in streams)
        series.append([t, *row.get("rates", [None, None]), listeners, row.get("cpu")])
        current = {}
        for s in streams or []:
            k = (s["path"], s["start"])
            item = previous.get(k)
            if not item or t-item["end"] > 3*INTERVAL:
                item = dict(path=s["path"], begin=t, peak=0, name=s["name"])
                sessions.append(item)
            title = " – ".join(filter(None, (s.get("artist"), s.get("title"))))
            if title and title != item.get("last"):
                tracks.append(dict(path=s["path"], title=title, time=t))
            item["last"] = title
            item.update(end=t, peak=max(item["peak"], int(s["listeners"] or 0)))
            current[k] = item
        previous = current
    return dict(latest=rows[-1] if rows else None, series=series, places=places,
                sessions=sessions[-100:][::-1], tracks=tracks[-100:][::-1])
