"""Sample the local Smart mount and rotation for 48 hours without changing playout."""
import json
import time

import dashboard
import rolling

TARGET = 48 * rolling.HOUR
DURATION = TARGET // 1000


def sample():
    try:
        info = dashboard.live_info()
        if info.get("live") and info.get("mix") and info.get("stream_start_iso8601"):
            return dict(source=info["stream_start_iso8601"], ms=info["rotation"]["ms"],
                        index=info["radio"]["index"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return {}


def summary(rows):
    valid = [r for r in rows if r.get("source")]
    gaps = sum(not 0 < b["time"]-a["time"] <= 90 for a,b in zip(rows,rows[1:]))
    span = rows[-1]["time"] - rows[0]["time"] if rows else 0
    low = min((r["ms"] for r in valid), default=0)
    starts = len({r["source"] for r in valid})
    refills = sum(b["ms"] > a["ms"] + 1000 for a,b in zip(valid,valid[1:]))
    return dict(seconds=span, missing=len(rows)-len(valid), gaps=gaps, min_ms=low,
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
            row = dict(first if not rows else sample(), time=int(time.time()))
            rows.append(row)
            print(json.dumps(row), file=log, flush=True)
            if __name__ == "__main__":
                print(f"{time.strftime('%H:%M:%S')} | {len(rows)} Messpunkte | "
                      + ("Stream OK" if row.get("source") else "Signal fehlt"), flush=True)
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
