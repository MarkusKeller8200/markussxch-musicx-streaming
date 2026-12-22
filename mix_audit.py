"""Read-only check of the Smart rotation. No names or audio in the report."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import subprocess

import rolling
import smartmix as mix


def phase_at(bass, bpm, time):
    # A local eight-beat window independent of cached phase and cue markers.
    radius = round(24000 / bpm)
    lo = max(0, round(time * 100) - radius)
    hi = min(len(bass), round(time * 100) + radius)
    if hi - lo < radius - 1:
        return None
    phase, quality = mix.pulse(bass[lo:hi], bpm, lo)
    if quality < .26 or sum(v > 0 for v in bass[lo:hi]) < 20:
        return None
    return math.remainder(phase - time, 60 / bpm)


def compare(pair, x, y, left, right):
    fade = pair["fade"]
    start = pair["end"] - fade
    cue = pair["start"]
    offsets = []
    for dt in (0, fade / 2, fade):
        a = phase_at(left[0], x["bpm"], start + dt)
        b = phase_at(right[0], y["bpm"], cue + dt)
        period = 120 / (x["bpm"] + y["bpm"])
        offsets.append(None if a is None or b is None else
                       round(1000 * math.remainder(b - a, period)))
    before = left[1][round((start - 5)*100):round(start*100)]
    after = right[1][round((cue + fade)*100):round((cue + fade + 5)*100)]
    delta = None
    if len(before) == len(after) == 500 and sum(before) and sum(after):
        delta = round(20 * math.log10(sum(after) / sum(before)), 1)
    flags = []
    if None in offsets:
        flags.append("Beat unsicher")
    if any(v is not None and abs(v) > 60 for v in offsets):
        flags.append("Phase prüfen")
    if delta is None or abs(delta) > 4:
        flags.append("Pegel prüfen")
    return dict(phase_ms=offsets, level_delta_db=delta, review=flags,
                cue=pair["cue"], predicted_ms=pair["drift"])


def audit(limit):
    plan = rolling.load()
    folder = Path(plan["folder"])
    cache = json.loads(mix.CACHE.read_text())
    pairs = json.loads((folder / "mix.json").read_text())
    counts = Counter()
    rows = []
    previous = None
    tracks = plan["tracks"]
    for i, (a, b) in enumerate(zip(tracks, tracks[1:]), 1):
        x, y = cache.get(a["id"]), cache.get(b["id"])
        pair, reason = mix.decision(a, b, x, y)
        saved = pairs.get(mix.media(a), {})
        if saved and saved != dict(pair or {}, next=mix.media(b)):
            counts["Plan abweichend"] += 1
            continue
        if not saved or not pair:
            counts[reason or "Mix fehlt"] += 1
            continue
        counts["Adaptiv"] += 1
        if len(rows) >= limit:
            continue
        try:
            def read(track):
                name = track["id"] + ".mp3"
                if Path(name).name != name:
                    raise ValueError("Ungültige ID")
                return mix.envelope(folder / name)
            left = previous[1] if previous and previous[0] == a["id"] else read(a)
            right = read(b)
            previous = b["id"], right
            rows.append(dict(position=i, **compare(pair, x, y, left, right)))
        except (OSError, ValueError, subprocess.SubprocessError):
            rows.append(dict(position=i, error="Audio nicht lesbar"))
    return dict(plan=counts, samples=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=8)
    print(json.dumps(audit(parser.parse_args().samples), ensure_ascii=True, indent=2))
