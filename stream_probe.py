"""Compare one live Smart transition against both local MP3 copies. Read only."""
import array
from contextlib import contextmanager
from collections import deque
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import dashboard
import rolling
import smartmix

RATE = 2000
WINDOW = 2 * RATE


def decoder():
    explicit = os.environ.get("MUSICX_FFMPEG")
    if explicit:
        return explicit
    binary = shutil.which("ffmpeg")
    if sys.platform == "win32" and (not binary or Path(binary).parent.name.lower() == "windowsapps"):
        root = os.environ.get("ProgramFiles")
        if root:
            bundled = Path(root)/"DJOID/resources/python_executable/kopf/_internal/ffmpeg.exe"
            if bundled.is_file():
                return str(bundled)
    return binary


@contextmanager
def stage(name):
    try:
        yield
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"{name}: Zeitlimit für FFmpeg überschritten") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or b"").decode(errors="replace").strip().splitlines()
        raise ValueError(f"{name}: FFmpeg {exc.returncode} – {detail[0][:160] if detail else 'Dekodierfehler'}") from exc
    except OSError as exc:
        error = getattr(exc, "reason", exc)
        code = getattr(error, "winerror", None) or getattr(error, "errno", None)
        raise ValueError(f"{name}: {type(error).__name__} ({code})") from exc


def decode(data):
    ffmpeg = decoder()
    if not ffmpeg:
        raise ValueError("FFmpeg fehlt")
    raw = subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-protocol_whitelist", "pipe",
                          "-f", "mp3", "-i", "pipe:0", "-ac", "1", "-af",
                          "highpass=f=100,lowpass=f=600", "-ar", str(RATE), "-t", "1800",
                          "-f", "s16le", "pipe:1"], input=data, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, timeout=45, check=True).stdout
    if not raw:
        raise ValueError("FFmpeg lieferte keine Audiodaten")
    pcm = array.array("h", raw)
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm


def signature(samples):
    # Bit order follows playback order. A common stream delay cancels between decks.
    return int("".join("1" if v > 0 else "0" for v in samples), 2)


def locate(output, reference):
    """Match polarity patterns. Reject silence, repeats and weak matches."""
    if len(reference) != WINDOW or len(output) < WINDOW or max(reference)-min(reference) < 60:
        return None
    target = signature(reference)
    if not WINDOW//4 < target.bit_count() < 3*WINDOW//4:
        return None
    mask = (1 << WINDOW) - 1
    bits = signature(output[:WINDOW-1])
    scores = []
    for value in output[WINDOW-1:]:
        bits = ((bits << 1) & mask) | int(value > 0)
        scores.append((bits ^ target).bit_count())
    best = min(scores)
    at = scores.index(best)
    other = min(min(scores[:max(0,at-20)], default=WINDOW),
                min(scores[at+21:], default=WINDOW))
    if best > .24*WINDOW or other-best < .04*WINDOW:
        return None
    return at


def measure(output, left, right, pair):
    # Two independent anchors outside the fade on each side.
    starts = []
    for signal, t, shifts in ((left, pair["end"]-pair["fade"], (-6,-3)),
                              (right, pair["start"], (pair["fade"]+1,pair["fade"]+4))):
        anchors = []
        for shift in shifts:
            pos = round((t+shift)*RATE)
            if pos < 0:
                return None
            match = locate(output, signal[pos:pos+WINDOW])
            if match is None:
                return None
            anchors.append(match - (pos-round(t*RATE)))
        if abs(anchors[0]-anchors[1]) > .005*RATE:
            return None
        starts.append(sum(anchors)/2)
    return round((starts[1]-starts[0])*1000/RATE, 1)


def source_audio(folder, uid, deck):
    with stage(f"Musikdatei {deck}"):
        data = (folder/(uid+".mp3")).read_bytes()
    with stage(f"FFmpeg Deck {deck}"):
        return decode(data)


def capture():
    with stage("Icecast-Status"):
        info = dashboard.live_info()
    pair = info.get("mix", {}).get("pair")
    if (not pair or not info.get("queue") or not info.get("stream_start_iso8601")
            or info.get("bitrate") not in (192, "192")):
        raise ValueError("Aktuell kein adaptiver Übergang mit 192 kbit/s")
    a, b = info["current"]["id"], info["queue"][0]["id"]
    if not all(re.fullmatch("[a-f0-9]{1,24}", uid) for uid in (a,b)):
        raise ValueError("Unbekannte Titel-ID")
    if pair["next"] != smartmix.media(info["queue"][0]):
        raise ValueError("Plan geändert")
    with stage("Lokaler Sendeplan"):
        folder = Path(rolling.load()["folder"])
    if folder.resolve().parent != rolling.STATE.parent.resolve() or not folder.name.startswith("radio-"):
        raise ValueError("Unbekannter Puffer")
    # Read before the rolling plan removes the outgoing file.
    left, right = source_audio(folder,a,"A"), source_audio(folder,b,"B")
    chunks = deque(maxlen=80)
    print("Warte auf Titelwechsel …", flush=True)
    deadline = time.monotonic() + 1900
    count = 0
    with stage("Icecast-Stream"), dashboard.upstream(dashboard.MOUNT) as stream:
        while time.monotonic() < deadline:
            chunk = stream.read(24000)
            if len(chunk) != 24000:
                raise ValueError("Stream abgebrochen")
            chunks.append(chunk)
            count += 1
            if count % 2:
                continue
            current = dashboard.live_info()
            uid = current.get("current", {}).get("id")
            if current.get("stream_start_iso8601") != info.get("stream_start_iso8601") or uid not in (a,b):
                raise ValueError("Quelle oder Reihenfolge geändert")
            if uid == b:
                tail = stream.read(32*24000)
                if len(tail) != 32*24000:
                    raise ValueError("Nachlauf unvollständig")
                if dashboard.live_info().get("stream_start_iso8601") != info["stream_start_iso8601"]:
                    raise ValueError("Quelle im Nachlauf gewechselt")
                with stage("FFmpeg Sendesignal"):
                    return measure(decode(b"".join(chunks)+tail),left,right,pair)
            if current.get("mix", {}).get("pair") != pair:
                raise ValueError("Übergang neu geplant")
    raise ValueError("Kein Wechsel innerhalb des Messfensters")


if __name__ == "__main__":
    try:
        offset = capture()
        print(json.dumps(dict(deck_b_ms=offset, reliable=offset is not None)))
    except (ValueError, KeyError) as exc:
        raise SystemExit(str(exc)) from None
