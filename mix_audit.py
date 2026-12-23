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


def trial(pair, x, y, left, right, original):
    """Dry run only. Keep the exit fixed and avoid changing explicit cues."""
    baseline = original["phase_ms"]
    if None in baseline or max(map(abs, baseline)) <= 60:
        return None
    for beats in (32, 16, 8):
        if beats > pair["beats"]:
            continue
        fade = round(beats * 60 / x["bpm"], 5)
        if fade < 3:
            continue
        candidate = dict(pair, fade=fade, startFade=fade, beats=beats,
                         drift=round(500*beats*abs(60/x["bpm"] - 60/y["bpm"])))
        offsets = compare(candidate, x, y, left, right)["phase_ms"]
        if None in offsets:
            continue
        shift = round((max(offsets) + min(offsets)) / 2)
        # Large shifts may reflect offbeats. Never chase a half-beat ambiguity.
        if abs(shift) > 80 or pair["cue"]:
            shift = 0
        # A negative correction at zero cannot precede the file. Try a full
        # four-beat bar later only inside the detected intro.
        options = [(shift, 0), (0, 0)]
        if not pair["cue"] and pair["start"] + 240/y["bpm"] + .08 <= y["intro"]:
            options.extend([(shift, 4), (0, 4)])
        for adjustment, skip in dict.fromkeys(options):
            start = round(pair["start"] + adjustment / 1000 + skip*60/y["bpm"], 5)
            if not 0 <= start <= 8 or start + fade > y["seconds"] - 12:
                continue
            if any(r > start and l < start + fade for l, r in y["breaks"]):
                continue
            candidate["start"] = start
            check = compare(candidate, x, y, left, right)
            after = check["phase_ms"]
            if None not in after and max(map(abs, after)) <= 45:
                return dict(beats=beats, shift_ms=adjustment, skip_beats=skip, phase_ms=after,
                            level_delta_db=check["level_delta_db"])
    return None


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
        expected = pair or mix.planned(a,b,x,y)
        if saved and saved != dict(expected or {}, next=mix.media(b)):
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
            data = compare(pair, x, y, left, right)
            rows.append(dict(position=i, **data, trial=trial(pair,x,y,left,right,data)))
        except (OSError, ValueError, subprocess.SubprocessError):
            rows.append(dict(position=i, error="Audio nicht lesbar"))
    return dict(plan=counts, samples=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=8)
    print(json.dumps(audit(parser.parse_args().samples), ensure_ascii=True, indent=2))
