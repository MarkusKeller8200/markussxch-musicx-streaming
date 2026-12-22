"""Sample the local Smart mount and rotation for 48 hours without changing playout."""
import json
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
        return dict(source=start, ms=info["rotation"]["ms"], index=info["radio"]["index"])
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
    starts = len({r["source"] for r in valid})
    refills = sum(b["ms"] > a["ms"] + 1000 for a,b in zip(valid,valid[1:]))
    return dict(seconds=span, missing=len(rows)-len(valid), gaps=gaps, min_ms=low,
                reasons=Counter(r.get("reason", "unknown") for r in rows if not r.get("source")),
                sources=starts, increases=refills,
                passed=bool(span >= DURATION and len(valid) == len(rows) and
                            not gaps and low >= TARGET and starts == 1 and refills))


def main(interrupted=None):
    first = sample()
    if not first:
        raise SystemExit("Kein messbarer Smart-Stream. Zugriff und Dashboard prüfen.")
    now = int(time.time())
    path = rolling.STATE.with_name(f"live-check-{now}.jsonl")
    rows = []
    with path.open("x", encoding="utf8") as log:
        print(path.name, flush=True)
        start = time.monotonic()
        while True:
            row = dict(first if not rows else measure(), time=int(time.time()))
            rows.append(row)
            print(json.dumps(row), file=log, flush=True)
            if __name__ == "__main__":
                print(f"{time.strftime('%H:%M:%S')} | {len(rows)} Messpunkte | "
                      + ("Stream OK" if row.get("source") else REASONS.get(row.get("reason"), "Messwert fehlt")), flush=True)
            if time.monotonic() - start >= DURATION:
                break
            if interrupted is None:
                time.sleep(60)
            elif interrupted():
                print("Messung gestoppt.", flush=True)
                break
    report = summary(rows)
    print(json.dumps(report))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    from musicx_launcher import service
    with service("live_check") as stopped:
        def interrupted():
            for _ in range(60):
                if stopped():
                    return True
                time.sleep(1)
            return stopped()

        result = main(interrupted)
        raise SystemExit(0 if stopped() else result)
