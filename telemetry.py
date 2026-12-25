"""Sample local pilot telemetry independently of open browser tabs."""
import csv
import ipaddress
import json
import os
import platform
from datetime import datetime
from functools import lru_cache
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
        db.execute("CREATE TABLE IF NOT EXISTS settings(name TEXT PRIMARY KEY, value TEXT)")
        db.execute("""CREATE TABLE IF NOT EXISTS traffic(
            source TEXT, t INTEGER, dt INTEGER, rx INTEGER, tx INTEGER, PRIMARY KEY(source,t))""")
        db.execute("""CREATE TABLE IF NOT EXISTS traffic_total(
            source TEXT PRIMARY KEY, first INTEGER, seconds INTEGER, down INTEGER, up INTEGER)""")
        db.execute("""CREATE TRIGGER IF NOT EXISTS sum_traffic AFTER INSERT ON traffic BEGIN
            INSERT INTO traffic_total VALUES(NEW.source, NEW.t-NEW.dt, NEW.dt, NEW.rx, NEW.tx)
            ON CONFLICT(source) DO UPDATE SET first=min(first,excluded.first),
                seconds=seconds+NEW.dt, down=down+NEW.rx, up=up+NEW.tx;
            END""")
        yield db


def linux_cores(cpuinfo, logical):
    """Only count complete socket/core pairs for all reported processors."""
    pairs = set()
    processors = set()
    for block in cpuinfo.split("\n\n"):
        fields = {k.strip(): v.strip() for k, v in
                  (line.split(":", 1) for line in block.splitlines() if ":" in line)}
        if "processor" not in fields:
            continue
        ids = [fields.get(key, "") for key in ("processor", "physical id", "core id")]
        if not all(value.isdecimal() for value in ids) or ids[0] in processors:
            return None
        processors.add(ids[0])
        pairs.add(tuple(ids[1:]))
    if logical is not None and len(processors) != logical:
        return None
    return len(pairs) or None


@lru_cache(maxsize=1)
def system_info():
    name = platform.system() + " " + platform.release()
    cores = None
    logical = os.cpu_count()
    try:
        if os.name == "nt":
            import ctypes as c
            kernel = c.windll.kernel32
            length = c.c_ulong()
            kernel.GetLogicalProcessorInformationEx(0, None, c.byref(length))
            buf = c.create_string_buffer(length.value)
            if kernel.GetLogicalProcessorInformationEx(0, buf, c.byref(length)):
                offset = count = 0
                while offset < length.value:
                    size = int.from_bytes(buf[offset+4:offset+8], "little")
                    if size < 8 or offset + size > length.value:
                        raise ValueError()
                    count += 1
                    offset += size
                cores = count or None
            name += " (Build " + platform.version().split(".")[-1] + ")"
        elif platform.system() == "Linux":
            try:
                name = platform.freedesktop_os_release().get("PRETTY_NAME", name)
            except (OSError, ValueError, AttributeError):
                pass
            cores = linux_cores(Path("/proc/cpuinfo").read_text(), logical)
    except (OSError, ValueError, AttributeError):
        pass
    return dict(os=name, arch=platform.machine(), logical=logical, cores=cores)


def uplink():
    # Count only one interface, never all bridges plus the same physical traffic.
    if not Path("/proc/net/dev").exists():
        return {}
    try:
        nic = os.getenv("MUSICX_WAN")
        if not nic:
            routes = [s.split() for s in Path("/proc/net/route").read_text().splitlines()[1:]]
            nic = min((r for r in routes if r[1] == "00000000" and int(r[3], 16) & 1),
                      key=lambda r: int(r[6]))[0]
        for line in Path("/proc/net/dev").read_text().splitlines():
            device, _, raw = line.partition(":")
            if device.strip() == nic and nic != "lo":
                fields = raw.split()
                boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
                return dict(wan=[int(fields[0]), int(fields[8])], nic=nic, boot=boot)
    except (OSError, ValueError, IndexError):
        pass
    return {}


def preferences(db, values=None):
    if values is not None:
        if (not isinstance(values, dict) or set(values) != {"limitGB", "mode", "source"}
                or type(values["limitGB"]) not in (int, float)
                or not 0 <= values["limitGB"] <= 100000000
                or values["mode"] not in ("both", "up", "down")
                or values["source"] not in ("icecast", "host")):
            raise ValueError("Invalid traffic settings")
        db.execute("INSERT OR REPLACE INTO settings VALUES('traffic',?)", (json.dumps(values),))
    entry = db.execute("SELECT value FROM settings WHERE name='traffic'").fetchone()
    return json.loads(entry[0]) if entry else dict(limitGB=0, mode="both", source="icecast")


def add_intervals(db, rows):
    last = None
    for row in rows:
        if last and 0 < (dt := row["time"]-last["time"]) <= 3*INTERVAL:
            for key, source, ids in (("net", "icecast", ("instance",)), ("wan", "host", ("nic", "boot"))):
                if key not in row or key not in last or not all(
                        row.get(i) and row[i] == last.get(i) for i in ids):
                    continue
                down, up = (x-y for x, y in zip(row[key], last[key]))
                if min(down, up) >= 0:
                    db.execute("INSERT OR IGNORE INTO traffic VALUES(?,?,?,?,?)",
                               (source, row["time"], dt, down, up))
        last = row


def traffic_totals(db, source, start, end):
    # Prorate the first interval when a calendar or selection boundary cuts it.
    down, up, covered, first = db.execute("""
        SELECT sum(rx * min(dt,t-?) * 1.0 / dt), sum(tx * min(dt,t-?) * 1.0 / dt),
               sum(min(dt,t-?)), min(t-dt)
        FROM traffic WHERE source=? AND t>? AND t<=?
    """, (start, start, start, source, start, end)).fetchone()
    return dict(down=round(down or 0), up=round(up or 0), seconds=covered or 0,
                start=start, first=max(start, first) if first is not None else None)


def traffic_report(db, hours, now):
    settings = preferences(db)
    source = settings["source"]
    total = db.execute("SELECT first,seconds,down,up FROM traffic_total WHERE source=?",
                       (source,)).fetchone()
    month = datetime.fromtimestamp(now).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return dict(settings=settings, month=traffic_totals(db, source, int(month.timestamp()), now),
                total=dict(zip(("first","seconds","down","up"),total)) if total else None,
                period=traffic_totals(db, source, now-hours*3600, now),
                label=month.strftime("%Y-%m"), system=system_info())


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
def connection(address=None, *, probe=False):
    # Only grouped geographic data leaves this function.
    key = None
    try:
        try:
            point = None if probe else locate(address)
        except (OSError, ValueError, csv.Error):
            point = ["Unbekannt", None, None]
        with database() as db:
            key = db.execute("INSERT INTO origins(t,place) VALUES(?,?)",
                             (int(time.time()), None if probe else json.dumps(point))).lastrowid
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
    result = {}
    try:
        usage = shutil.disk_usage(ROOT)
        result.update(disk=usage.used, capacity=usage.total, diskFree=usage.free)
    except OSError:
        pass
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
    row.update(uplink())
    rates(row, last)
    if row["time"]//300 != last.get("time", 0)//300:
        row["storage"] = storage()
    else:
        row["storage"] = last.get("storage", {})
    return row


def record(row):
    with database() as db:
        # NULL place identifies internal probes. No addresses enter the history.
        counts = db.execute("SELECT count(place),count(*)-count(place) FROM origins WHERE t BETWEEN ? AND ?",
                            (row["time"]-90, row["time"])).fetchone()
        sample = dict(row, audience=dict(player=counts[0], probes=counts[1]))
        db.execute("INSERT OR REPLACE INTO samples VALUES(?,?)", (row["time"], json.dumps(sample)))
        if not db.execute("SELECT 1 FROM settings WHERE name='backfill'").fetchone():
            add_intervals(db, (json.loads(s) for s, in db.execute("SELECT data FROM samples ORDER BY t")))
            db.execute("INSERT INTO settings VALUES('backfill','1')")
        else:
            prev = db.execute("SELECT data FROM samples WHERE t<? ORDER BY t DESC LIMIT 1",
                              (row["time"],)).fetchone()
            if prev:
                add_intervals(db, [json.loads(prev[0]), row])
        db.execute("DELETE FROM traffic WHERE t < ?", (row["time"]-40*DAY,))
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


def signal_status(now):
    try:
        result = json.loads(music_library.CACHE.with_name("signal-watch.json").read_text("utf8"))
        if not 0 <= now-result["time"] <= 18:
            return "stale"
        if result["status"] in ("sound", "quiet", "silent", "checking", "undecodable",
                                "reconnecting", "offline", "stopped"):
            return result["status"]
    except (OSError, TypeError, ValueError, KeyError):
        pass
    return None


def history(hours):
    now = int(time.time())
    since = now-hours*3600
    with database() as db:
        report = traffic_report(db, hours, int(time.time()))
        places = [json.loads(p)+[n] for p, n in db.execute(
            "SELECT place,count(*) FROM origins WHERE place IS NOT NULL AND t >= ? GROUP BY place ORDER BY count(*) DESC",
            (int(time.time())-90,))]
        rows = [json.loads(data) for data, in db.execute(
            "SELECT data FROM samples WHERE t BETWEEN ? AND ? ORDER BY t", (since-3*INTERVAL, now))]
    series, sessions, tracks = [], [], []
    previous = {}
    last_titles = {}
    for row in rows:
        t = row["time"]
        streams = row["streams"]
        listeners = None if streams is None else sum(int(s["listeners"] or 0) for s in streams)
        if t >= since:
            series.append([t, *row.get("rates", [None, None]), listeners, row.get("cpu")])
        current = {}
        for s in streams or []:
            k = (s["path"], s["start"])
            item = previous.get(k)
            if not item or t-item["end"] > 3*INTERVAL:
                item = dict(path=s["path"], begin=t, peak=0, name=s["name"])
                if t >= since:
                    sessions.append(item)
            elif item["end"] < since <= t:
                item = dict(path=s["path"], begin=t, peak=0, name=s["name"])
                sessions.append(item)
            title = " – ".join(filter(None, (s.get("artist"), s.get("title"))))
            if title:
                # An unchanged mount start and title can outlive a dashboard restart.
                prior = last_titles.get(s["path"])
                identity = (s["start"], title)
                if t >= since and (prior != identity or (not s["start"] and k not in previous)):
                    tracks.append(dict(path=s["path"], title=title, time=t))
                last_titles[s["path"]] = identity
            item.update(end=t, peak=max(item["peak"], int(s["listeners"] or 0)))
            current[k] = item
        previous = current
    audience = [r["audience"] for r in rows if r["time"] >= since and "audience" in r]
    totals = {key: dict(latest=audience[-1][key], peak=max(a[key] for a in audience),
                        mean=round(sum(a[key] for a in audience)/len(audience), 2))
              for key in ("player", "probes")} if audience else None
    if series:
        rows[-1].pop("boot", None)
    return dict(traffic=report, audience=totals, signal=signal_status(now), latest=rows[-1] if series else None, series=series, places=places,
                sessions=sessions[-100:][::-1], tracks=tracks[-100:][::-1])
