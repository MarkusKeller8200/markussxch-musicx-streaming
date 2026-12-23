"""Read-only timing check for the local test channel, outside transitions."""
import argparse
import array
import json
import re
import statistics
import subprocess
import sys
import urllib.request
import uuid
from pathlib import Path

import dashboard
import rolling
from stream_probe import RATE, WINDOW, decode, decoder, locate, stage


def expected(clock):
    start = clock.get("start")
    windows = clock.get("windows") or []
    if start is None or not windows:
        raise ValueError("Keine Zeitachse für diese Hörverbindung")
    for w in windows:
        p = w["plan"]
        if start + 6 <= w["zero"]:
            return w["tracks"][0], p["end"] - p["fade"] + start - w["zero"]
        if start < w["zero"] + p["fade"] + p.get("returnSeconds", 0) + 1:
            raise ValueError("Mix oder Tempo-Rückführung aktiv, später erneut messen")
    raise ValueError("Nächstes Titelpaar noch nicht verfügbar")


def reference(uid, begin):
    folder = Path(rolling.load()["folder"]).resolve()
    if (not re.fullmatch("[a-f0-9]{1,24}", uid) or not folder.name.startswith("radio-")
            or folder.parent != rolling.STATE.parent.resolve()):
        raise ValueError("Ungültige Titelreferenz")
    # Use the same decoded sample clock as test_channel.body, including MP3 timestamp gaps.
    filters = f"asetpts=N/SR/TB,atrim=start={begin}:end={begin+8},asetpts=PTS-STARTPTS"
    ffmpeg = decoder()
    if not ffmpeg:
        raise ValueError("FFmpeg fehlt")
    with stage("Titelreferenz"):
        raw = subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-threads", "1",
                              "-i", str(folder/(uid+".mp3")), "-af", filters+",highpass=f=100,lowpass=f=600",
                              "-ar", str(RATE), "-ac", "1", "-f", "s16le", "pipe:1"],
                             check=True, capture_output=True, timeout=30).stdout
    samples = array.array("h", raw)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def compare(audio, original, offset):
    # Two disjoint two-second anchors. Positive means the audio is ahead of the display.
    matches = []
    for sec in (1, 3):
        i = sec * RATE
        pos = locate(original, audio[i:i+WINDOW])
        if pos is None:
            raise ValueError("Audiosignal nicht eindeutig zuordenbar")
        matches.append(round(1000*((pos-i)/RATE-offset), 1))
    if abs(matches[0]-matches[1]) > 5:
        raise ValueError("Messpunkte widersprechen sich")
    return dict(reliable=True, audio_minus_clock_ms=round(statistics.mean(matches), 1),
                anchors_ms=matches)


def probe():
    base = f"http://127.0.0.1:{dashboard.PORT}"
    query = "?listen="+str(uuid.uuid4())
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with stage("Testsender"), client.open(base+"/musicx-test.mp3"+query, timeout=10) as stream:
        with client.open(base+"/api/status"+query, timeout=7) as response:
            track, position = expected(json.load(response).get("listenerClock") or {})
        data = stream.read(6*24000)
        if len(data) != 6*24000:
            raise ValueError("Testsender unterbrochen")
    begin = max(0, position-1)
    with stage("MP3-Signal"):
        audio = decode(data)
    result = compare(audio, reference(track["id"], begin), position-begin)
    return dict(title=track["title"], position_s=round(position, 3), **result)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        print(json.dumps(probe(), ensure_ascii=False))
    except (ValueError, OSError, KeyError, IndexError) as error:
        print(json.dumps(dict(reliable=False, reason=str(error)), ensure_ascii=False))
        sys.exit(1)
