"""Local-only TagStudio handoff. Never serve the resulting paths over HTTP."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile

import mp3_import


ISSUES = {
    "header": "MP3-Frame-Header fehlt",
    "decoder": "Decoderfehler",
    "duration": "Laufzeitabweichung",
    "silent": "Stille",
    "unreadable": "Nicht lesbar",
    "signal": "Signal prüfen",
}


def cell(value):
    if not isinstance(value, str):
        return value
    value = " ".join(value.splitlines())
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def first_error(path):
    """Approximate the first decoder stop by counting mono PCM samples."""
    from stream_probe import decoder
    exe = decoder()
    if not exe:
        return None
    try:
        with tempfile.TemporaryFile() as pcm:
            run = subprocess.run(
                [exe, "-nostdin", "-v", "error", "-threads", "1", "-xerror",
                 "-i", str(path), "-map", "0:a:0", "-vn", "-t", "1800",
                 "-ar", "8000", "-ac", "1", "-f", "s16le", "pipe:1"],
                stdout=pcm, stderr=subprocess.PIPE, timeout=90)
            if run.returncode and any(msg in run.stderr.lower() for msg in
                                      (b"header missing", b"invalid data", b"error decoding")):
                return pcm.tell() // 16
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None


def export(catalog, rows, parent, *, locate=False):
    root = Path(catalog["root"]).resolve(strict=True)
    lists = {"Audio": [], "Cover": []}
    report = []
    skipped = 0
    seen = set()
    for track, row in zip(catalog["tracks"], rows, strict=True):
        check = row.get("analysis", {}).get("audioCheck") or {}
        if check.get("status") not in ("warning", "unreadable", "ok"):
            skipped += 1
            continue
        if check["status"] == "ok" and not check.get("coverWarning"):
            continue
        try:
            path = Path(track["path"]).resolve(strict=True)
            if (not path.is_relative_to(root) or path.suffix.lower() != ".mp3"
                    or len(str(path).splitlines()) != 1 or not path.is_file()):
                raise ValueError
            stat = path.stat()
            if (stat.st_size, stat.st_mtime_ns) != (track["size"], track["stamp"]):
                raise ValueError
        except (OSError, ValueError, RuntimeError):
            skipped += 1
            continue
        if path in seen:
            continue
        seen.add(path)
        base = [str(path), track["id"], track.get("artist"), track.get("title")]
        if check["status"] != "ok":
            lists["Audio"].append(str(path))
            issues = check.get("issues") or [check["status"]]
            where = remaining = None
            if locate and ("header" in issues or "decoder" in issues):
                where = first_error(path)
                if where is not None and check.get("decodedMs"):
                    remaining = max(0, check["decodedMs"] - where)
            report.append(base + ["Audio", ", ".join(ISSUES.get(k, k) for k in issues),
                                  check.get("deltaMs"), "Auf Kopie vollständig dekodieren",
                                  where, remaining])
        if check.get("coverWarning"):
            lists["Cover"].append(str(path))
            report.append(base + ["Cover", "Eingebettetes Bild prüfen", None,
                                  "APIC auf Kopie prüfen", None, None])

    directory = Path(tempfile.mkdtemp(prefix="MusiCX-TagStudio-", dir=parent)).resolve()
    for name, paths in lists.items():
        with (directory / f"MusiCX-{name}.m3u8").open("x", encoding="utf-8", newline="\n") as f:
            print("#EXTM3U", file=f)
            for path in paths:
                print(path, file=f)
    with (directory / "MusiCX-Befunde.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Pfad", "MusiCX-ID", "Interpret", "Titel", "Kategorie",
                         "Befund", "Abweichung ms", "Empfehlung",
                         "Erster Decoderstopp ca. ms", "Rest ab Stopp ca. ms"])
        writer.writerows(map(cell, line) for line in report)
    return directory, {k: len(v) for k, v in lists.items()}, skipped


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Private Prüflisten mit absoluten MP3-Pfaden")
    parser.add_argument("ziel", type=Path, help="Bestehendes Verzeichnis ausserhalb des Repos")
    parser.add_argument("--locate", action="store_true", help="Erste Fehlerstelle mit FFmpeg schätzen")
    args = parser.parse_args()
    catalog = mp3_import.library.load()
    rows = [{} for _ in catalog["tracks"]]
    mp3_import.audio_analysis.attach(mp3_import.QUALITY, catalog["tracks"], rows)
    folder, counts, skipped = export(catalog, rows, args.ziel, locate=args.locate)
    print(folder)
    print(f"Audio {counts['Audio']} | Cover {counts['Cover']} | Ungeprüft oder übersprungen {skipped}")
