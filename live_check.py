"""Sample the local Smart or Adaptive mount without changing playout."""
import argparse
import json
import os
import re
import time
from collections import Counter
from http.client import HTTPException

import dashboard
import rolling

TARGET = 48 * rolling.HOUR
DURATION = TARGET // 1000


REASONS = {
    "status_error": "Icecast-Status nicht lesbar",
    "mount_missing": "Stream nicht im Icecast-Status",
    "title_unmatched": "Stream aktiv, Titel nicht zugeordnet",
    "rotation_unavailable": "Stream aktiv, Sendeplan nicht lesbar",
    "mix_missing": "Stream aktiv, Mixdaten fehlen",
    "start_missing": "Stream aktiv, Startzeit fehlt",
}


def measure():
    try:
        info = dashboard.live_info()
        if not info.get("live"):
            return dict(reason="mount_missing")
        start = info.get("stream_start_iso8601")
        reason = info.get("rotation_error")
        if not reason and not info.get("mix"):
            reason = "mix_missing"
        if not reason and not start:
            reason = "start_missing"
        if reason:
            return dict(reason=reason, mount_start=start)
        row = dict(source=start, ms=info["rotation"]["ms"], index=info["radio"]["index"])
        if info.get("server_name"):
            row["engine"] = info["server_name"]
        if info.get("fallback"):
            row["fallback"] = True
        return row
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError):
        return dict(reason="status_error")


def sample():
    # The launcher waits for a complete reading before starting a test.
    row = measure()
    return row if row.get("source") else {}


def summary(rows):
    valid = [r for r in rows if r.get("source")]
    gaps = sum(not 0 < b["time"]-a["time"] <= 90 for a,b in zip(rows,rows[1:]))
    span = rows[-1]["time"] - rows[0]["time"] if rows else 0
    low = min((r["ms"] for r in valid), default=0)
    starts = len({(r.get("engine"),r["source"]) for r in valid})
    fallback = sum(bool(r.get("fallback")) for r in rows)
    refills = sum(b["ms"] > a["ms"] + 1000 for a,b in zip(valid,valid[1:]))
    longest = changes = current = 0
    for a,b in zip(rows,rows[1:]):
        delta = b["time"]-a["time"]
        same = (a.get("engine"),a.get("source")) == (b.get("engine"),b.get("source"))
        if a.get("source") and b.get("source") and not same:
            changes += 1
        if (same and a.get("source") and not a.get("fallback") and not b.get("fallback")
                and min(a["ms"],b["ms"]) >= TARGET and 0 < delta <= 90):
            current += delta
            longest = max(longest,current)
        else:
            current = 0
    problems = []
    for condition, reason in (
            (span < DURATION, "duration"), (len(valid) != len(rows), "missing"),
            (fallback, "fallback"), (gaps, "gap"), (low < TARGET, "reserve"),
            (starts != 1, "source"), (not refills, "no_refill")):
        if condition:
            problems.append(reason)
    return dict(source_changes=changes,longest_ok_seconds=longest,seconds=span, missing=len(rows)-len(valid), gaps=gaps, min_ms=low,
                current_ok_seconds=current, remaining_ok_seconds=max(0,DURATION-current),
                unmet=problems,
                reasons=Counter(r.get("reason", "unknown") for r in rows if not r.get("source")),
                sources=starts, increases=refills, fallback=fallback,
                resumes=sum(bool(r.get("resumed")) for r in rows),
                passed=not problems)


def latest():
    files = rolling.STATE.parent.glob("live-check-*.jsonl")
    path = max(files, key=lambda p: p.name, default=None)
    if not path:
        return {"state": "absent"}
    rows = []
    with path.open(encoding="utf8") as log:
        for line in log:
            if not line.endswith("\n"):
                break
            try:
                item = json.loads(line)
                if isinstance(item, dict) and type(item.get("time")) is int:
                    if item.get("source") and type(item.get("ms")) is not int:
                        item = dict(time=item["time"], reason="rotation_unavailable")
                    rows.append(item)
            except ValueError:
                continue
    report = summary(rows)
    last = rows[-1] if rows else {}
    age = int(time.time())-last["time"] if rows else None
    if report["seconds"] >= DURATION:
        state = "passed" if report["passed"] else "failed"
    elif age is None or age>90 or age<0:
        state = "stale"
    elif not last.get("source"):
        state = "missing"
    else:
        state = "fallback" if last.get("fallback") else "running"
    return dict(report, state=state, file=path.name, samples=len(rows), last=last, age=age)


def resumable(marker, first, now):
    """Only resume an intact unfinished log belonging to the managed task."""
    if not marker.exists():
        return None, []
    name = marker.read_text(encoding="ascii").strip()
    if not re.fullmatch(r"live-check-[0-9]{1,20}\.jsonl", name):
        return None, []
    path = rolling.STATE.with_name(name)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
        return None, []
    try:
        text = path.read_text(encoding="utf8")
        if not text.endswith("\n"):
            return None, []
        rows = [json.loads(line) for line in text.splitlines()]
        for row in rows:
            if (type(row.get("time")) is not int or type(row.get("ms")) is not int
                    or row.get("source") != first["source"] or row.get("engine") != first.get("engine")
                    or row.get("fallback")):
                return None, []
        report = summary(rows)
        if (rows and not report["gaps"] and report["seconds"] < DURATION
                and not first.get("fallback") and 0 < now-rows[-1]["time"] <= 90):
            return path, rows
    except (ValueError, TypeError, AttributeError, KeyError):
        pass
    return None, []


def managed(interrupted):
    from musicx_launcher import HOME
    marker = HOME / "live_check.watch"
    try:
        result = main(interrupted, marker)
    except KeyboardInterrupt:
        marker.unlink(missing_ok=True)
        raise
    # Leave the marker on unexpected exit only.
    marker.unlink(missing_ok=True)
    return result


def main(interrupted=None, marker=None):
    first = measure()
    if not first.get("source"):
        raise SystemExit(REASONS.get(first.get("reason"), "Kein messbarer Stream"))
    now = int(time.time())
    path, rows = resumable(marker, first, now) if marker else (None, [])
    if path is None:
        path = rolling.STATE.with_name(f"live-check-{now}.jsonl")
    with path.open("a" if rows else "x", encoding="utf8") as log:
        print(path.name, flush=True)
        if marker:
            rolling.atomic(marker, path.name)
        start = time.monotonic() - (now-rows[0]["time"] if rows else 0)
        row = dict(first, time=now)
        if rows:
            row["resumed"] = True
        while True:
            rows.append(row)
            print(json.dumps(row), file=log, flush=True)
            if __name__ == "__main__":
                print(f"{time.strftime('%H:%M:%S')} | {len(rows)} Messpunkte | "
                      + ("Ersatzquelle" if row.get("fallback") else row.get("engine","Stream OK")
                         if row.get("source") else REASONS.get(row.get("reason"), "Messwert fehlt")), flush=True)
            if time.monotonic() - start >= DURATION:
                break
            if interrupted is None:
                time.sleep(60)
            elif interrupted():
                print("Messung gestoppt.", flush=True)
                break
            row = dict(measure(), time=int(time.time()))
    report = summary(rows)
    print(json.dumps(report))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="Letzte Messreihe prüfen")
    if parser.parse_args().status:
        print(json.dumps(latest(), ensure_ascii=False))
        raise SystemExit(0)
    from musicx_launcher import service
    with service("live_check") as stopped:
        def interrupted():
            for _ in range(60):
                if stopped():
                    return True
                time.sleep(1)
            return stopped()

        result = managed(interrupted) if os.getenv("MUSICX_TAB")=="live_check" else main(interrupted)
        raise SystemExit(0 if stopped() else result)
