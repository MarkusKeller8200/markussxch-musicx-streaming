"""Compare one live Smart transition against both local MP3 copies. Read only."""
import array
import argparse
import statistics
from contextlib import contextmanager
from collections import deque
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler

import dashboard
import rolling
import smartmix

RATE = 2000
WINDOW = 2 * RATE


def check_stop():
    if __name__ == "__main__" and stopped():
        raise SystemExit(0)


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


def level_reading(pcm, rate, fade):
    """Stereo RMS of complete two-second windows on the encoded output."""
    width = 4*rate
    positions = (0,round((1+fade/2)*rate)*2,round((2+fade)*rate)*2)
    levels = []
    for pos in positions:
        window = pcm[pos:pos+width]
        if len(window)!=width:
            return None
        power = sum(v*v for v in window)/width
        if power < 1:
            return None
        levels.append(round(10*math.log10(power/32768**2),1))
    return levels


def stream_levels(data, start, fade):
    if start<2 or not 2<=fade<=16.01:
        return None
    exe = decoder()
    if not exe:
        return None
    raw = subprocess.run([exe,"-nostdin","-v","error","-threads","1","-protocol_whitelist","pipe",
                          "-f","mp3","-i","pipe:0","-ss",str(start-2),"-t",str(fade+4.05),
                          "-ac","2","-ar","44100","-f","s16le","pipe:1"],
                         input=data,capture_output=True,check=True,timeout=20).stdout
    pcm = array.array("h",raw)
    if sys.byteorder!="little":
        pcm.byteswap()
    return level_reading(pcm,44100,fade)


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


def measure(output, left, right, pair, details=None, *, encoded=None):
    # Replace missing anchors only. Never discard a contradictory match.
    if details is None:
        details = {}
    starts = []
    origin = pair["start"]
    after = pair["fade"]
    if pair.get("mode") in ("swap","blend"):
        # test_channel.body resumes the original at plan.resume after the
        # renderer's tempo ramp and two seconds at native speed.
        ramp, resume = pair.get("returnSeconds"), pair.get("resume")
        if not all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in (ramp,resume)):
            details["reason"] = "Tempo-Rückführung nicht dokumentiert"
            return None
        tail = pair.get("tail", ramp+2)
        if type(tail) not in (int,float) or not math.isfinite(tail) or not ramp <= tail <= 60:
            details["reason"] = "Ungültiger Nachlauf"
            return None
        after += tail
        origin = resume - after
        details["return_seconds"] = ramp
        details["tempo_offset_ms"] = round((origin-pair["start"])*1000,1)
    for deck, signal, t, shifts in (
            ("A", left, pair["end"]-pair["fade"], (-6, -3, -9, -12)),
            ("B", right, origin, [after+s for s in (1, 4, 7, 10)])):
        anchors = []
        used = details["anchors_"+deck] = []
        for shift in shifts:
            pos = round((t+shift)*RATE)
            if pos < 0 or pos+WINDOW > len(signal):
                continue
            match = locate(output, signal[pos:pos+WINDOW])
            if match is None:
                continue
            used.append(shift)
            anchors.append(match - (pos-round(t*RATE)))
            if len(anchors) == 2:
                break
        if len(anchors) < 2:
            details["reason"] = f"Deck {deck}: zu wenige eindeutige Messpunkte"
            return None
        if abs(anchors[0]-anchors[1]) > .005*RATE:
            details["reason"] = f"Deck {deck}: Messpunkte weichen um mehr als 5 ms ab"
            return None
        starts.append(sum(anchors)/2)
    offset = round((starts[1]-starts[0])*1000/RATE, 1)
    if encoded is not None and abs(offset)<=60:
        try:
            levels = stream_levels(encoded,starts[0]/RATE,pair["fade"])
            if levels:
                details["streamDbfs"] = levels
        except (ValueError,OSError,subprocess.SubprocessError):
            pass  # The optional level reading must not discard a timing measurement.
    return offset


def source_audio(folder, uid, deck):
    with stage(f"Musikdatei {deck}"):
        data = (folder/(uid+".mp3")).read_bytes()
    with stage(f"FFmpeg Deck {deck}"):
        return decode(data)


class PlanChanged(ValueError):
    """The audio cannot be attributed to the planned pair."""


def probe_info():
    info = dashboard.live_info()
    if not info.get("adaptive"):
        return info
    # The static Smart rotation does not contain the renderer's final mix points.
    client = build_opener(ProxyHandler({}))
    with client.open(f"http://127.0.0.1:{dashboard.PORT}/api/status", timeout=5) as response:
        actual = json.load(response)
    plan = (actual.get("engineWindow") or {}).get("plan") or {}
    tracks = [actual.get("current") or {}, *(actual.get("queue") or [])[:1]]
    if (not actual.get("adaptive") or info.get("stream_start_iso8601") != actual.get("stream_start_iso8601")
            or len(tracks)!=2 or plan.get("ids") != [t.get("id") for t in tracks]
            or plan.get("mode") not in ("swap","blend","none")):
        return dict(info, mix={})
    pair = dict(plan, next=smartmix.media(tracks[1]), beats=max(0,len(plan.get("barTimes",[]))-1)*4)
    return dict(actual, mix=dict(pair=pair))


def eligible(pair):
    return bool(pair and (pair.get("beats") or pair.get("mode")=="none"))


def capture(info=None, details=None):
    if info is None:
        with stage("Icecast-Status"):
            info = probe_info()
    pair = info.get("mix", {}).get("pair")
    if (not eligible(pair) or not info.get("queue") or not info.get("stream_start_iso8601")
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
            check_stop()
            chunk = stream.read(24000)
            if len(chunk) != 24000:
                raise ValueError("Stream abgebrochen")
            chunks.append(chunk)
            count += 1
            if count % 2:
                continue
            current = dashboard.live_info()
            uid = current.get("current", {}).get("id")
            if current.get("stream_start_iso8601") != info.get("stream_start_iso8601"):
                raise ValueError("Quelle geändert")
            if uid not in (a,b):
                raise PlanChanged("Titel nicht zugeordnet oder Reihenfolge geändert")
            if uid == b:
                blocks = []
                seconds = max(32, math.ceil(pair.get("tail", pair.get("returnSeconds",0)+2))+14)
                if seconds > 76:
                    raise ValueError("Nachlauf ausserhalb des Messfensters")
                for _ in range(seconds):
                    check_stop()
                    blocks.append(stream.read(24000))
                tail = b"".join(blocks)
                if len(tail) != seconds*24000:
                    raise ValueError("Nachlauf unvollständig")
                if dashboard.live_info().get("stream_start_iso8601") != info["stream_start_iso8601"]:
                    raise ValueError("Quelle im Nachlauf gewechselt")
                with stage("FFmpeg Sendesignal"):
                    data = b"".join(chunks)+tail
                    return measure(decode(data),left,right,pair,details,encoded=data if details is not None else None)
            if not info.get("adaptive") and current.get("mix", {}).get("pair") != pair:
                raise PlanChanged("Übergang neu geplant")
    raise ValueError("Kein Wechsel innerhalb des Messfensters")


def previous(name, count, legacy_source=None):
    if not re.fullmatch(r"mix-probe-[0-9]{1,20}\.jsonl", name):
        raise ValueError("Nur Protokollnamen aus dem Messordner angeben")
    path = rolling.STATE.with_name(name)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 512000:
        raise ValueError("Ungültiges Messprotokoll")
    rows = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    if not 0 < len(rows) < count:
        raise ValueError("Messreihe leer oder Ziel bereits erreicht")
    source = None
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict) or type(row.get("number")) is not int or row["number"] != n:
            raise ValueError("Ungültige Messfolge")
        stamp = row.get("source", legacy_source)
        if not isinstance(stamp, str) or not stamp or (source and source != stamp):
            raise ValueError("Quellstart fehlt oder wechselt. Bei alten Protokollen --legacy-source prüfen.")
        source = stamp
        ms = row.get("deck_b_ms")
        valid = type(ms) in (int, float) and -3600000 <= ms <= 3600000 and math.isfinite(ms)
        if "deck_b_ms" not in row or row.get("reliable") is not valid or (not valid and ms is not None):
            raise ValueError("Ungültiger Messwert")
        row["source"] = source
    return rows, source


def latest_series():
    """Return the latest local series and its recorded source. Never guess a source."""
    path = max(rolling.STATE.parent.glob("mix-probe-*.jsonl"), default=None)
    if path is None:
        return None
    if (re.fullmatch(r"mix-probe-[0-9]{1,20}\.jsonl", path.name)
            and not path.is_symlink() and path.is_file() and path.stat().st_size == 0):
        return None  # A new series writes its first row only after a transition.
    rows, source = previous(path.name, 101)
    target = rows[-1].get("target")
    if target is not None and (type(target) is not int or not len(rows) <= target <= 100):
        raise ValueError("Ungültiges Messziel")
    return path.name, len(rows), target, source


def resume_latest():
    latest = latest_series()
    if not latest:
        raise ValueError("Keine Messreihe")
    name, seen, target, source = latest
    if seen >= (target or 10):
        raise ValueError("Messziel bereits erreicht")
    series(target or 10, name)


def series(count, resume=None, legacy_source=None):
    with stage("Messprotokoll"):
        rows, source = previous(resume, count, legacy_source) if resume else ([], None)
    if resume:
        with stage("Icecast-Status"):
            if dashboard.live_info().get("stream_start_iso8601") != source:
                raise ValueError("Quelle gewechselt oder offline")
    path = rolling.STATE.with_name(f"mix-probe-{time.time_ns()}.jsonl")
    values = [r["deck_b_ms"] for r in rows if r["reliable"]]
    seen = len(rows)
    deadline = time.monotonic()+3600*(count-seen)
    with stage("Messprotokoll"), path.open("x",encoding="utf8") as log:
        print(path.name,flush=True)
        for row in rows:
            print(json.dumps(row),file=log,flush=True)
        if resume:
            print(f"{seen} von {count} übernommen. Weiter mit Messung {seen+1}",flush=True)
        while seen != count and time.monotonic()<deadline:
            check_stop()
            with stage("Icecast-Status"):
                info = probe_info()
            stamp = info.get("stream_start_iso8601")
            if not stamp or source and stamp != source:
                raise ValueError("Quelle gewechselt oder offline")
            source = stamp
            pair = info.get("mix",{}).get("pair")
            if not eligible(pair):
                time.sleep(10)
                continue
            details = {}
            if info.get("adaptive"):
                details.update(engine="adaptive", mode=pair["mode"], plan_stamp=pair["stamp"])
                if pair["mode"] in ("swap", "blend"):
                    timing = smartmix.probe_timing(pair, pair["fade"])
                    if timing:
                        details["timing"] = timing
                    phase = smartmix.probe_phase(pair)
                    if phase:
                        details["beatPhase"] = phase
            try:
                offset = capture(info, details)
            except PlanChanged as exc:
                print(f"Übersprungen: {exc}",flush=True)
                time.sleep(10)
                continue
            seen += 1
            row = dict(number=seen,target=count,source=source,time=int(time.time()),deck_b_ms=offset,reliable=offset is not None,
                       fade=pair["fade"],beats=pair["beats"],bpm=info["current"].get("bpm"),**details)
            if resume and seen == len(rows)+1:
                row["resumed_from"] = resume
            if info.get("queue"):
                row["transition"] = [info["current"]["id"], info["queue"][0]["id"],
                                     pair["end"], pair["start"], pair["fade"]]
            print(json.dumps(row),file=log,flush=True)
            print(json.dumps(row),flush=True)
            if offset is not None:
                values.append(offset)
    print(json.dumps(dict(measured=seen or 0,reliable=len(values),
                          median_ms=statistics.median(values) if values else None,
                          min_ms=min(values,default=None),max_ms=max(values,default=None))))


if __name__ == "__main__":
    from musicx_launcher import service
    parser = argparse.ArgumentParser()
    parser.add_argument("--count",type=int,default=1)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--resume", help="Dateiname einer unvollständigen Messreihe")
    group.add_argument("--resume-latest", action="store_true", help="Letzte Reihe mit Quellstart bis zum gespeicherten Ziel oder 10 fortsetzen")
    parser.add_argument("--legacy-source", help="Geprüfter Icecast-Startzeitpunkt für alte Messreihen")
    args = parser.parse_args()
    count = args.count
    if args.resume and count < 2 or args.legacy_source and not args.resume:
        parser.error("Fortsetzung benötigt --resume und --count mit der Gesamtzahl")
    if not 1 <= count <= 100:
        parser.error("1 bis 100 Messungen")
    with service("stream_probe") as stopped:
        try:
            if args.resume_latest:
                resume_latest()
            elif count == 1:
                offset = capture()
                print(json.dumps(dict(deck_b_ms=offset, reliable=offset is not None)))
            else:
                series(count, args.resume, args.legacy_source)
        except (ValueError, KeyError, OSError) as exc:
            raise SystemExit(str(exc)) from None
