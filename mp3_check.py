"""Inspect supported embedded metadata without consulting the library or DJ cache."""
import argparse
import json
from pathlib import Path

import dj_tags
import mp3_duration
import music_library


def check(path, *, track=None):
    if track is None:
        track = music_library.read_track(path, allow_filename=False)
    ms, method = mp3_duration.length_ms(path)
    dj = dj_tags.read(path, ms)
    missing = [key for key in ("title", "artist", "bpm", "key") if not track[key]]
    if not dj["grid"]:
        missing.append("beatgrid")
    if dj["outro_ms"] is None:
        missing.append("outro")
    return dict(missing_or_unreadable=missing, duration_ms=ms, duration_source=method,
                grid_source=(dj["grid"] or {}).get("source"), cue_count=len(dj["cues"]),
                confirmed_downbeat=(dj["grid"] or {}).get("confirmed_shift"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    failed = False
    for index, path in enumerate(parser.parse_args().files, 1):
        try:
            result = check(path)
        except (OSError, ValueError) as error:
            result = {"error": "file_unreadable" if isinstance(error, OSError)
                      else "missing_or_unsupported_id3" if str(error) == "ID3 version"
                      else "invalid_tags_or_audio"}
            failed = True
        print(json.dumps(dict(number=index, **result)))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
