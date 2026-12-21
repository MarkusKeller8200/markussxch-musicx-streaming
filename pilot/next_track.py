"""Resolve one immutable media path from the latest atomic playlist."""
from pathlib import Path
import re


def choose(playlist, cursor):
    paths = playlist.read_text(encoding="utf8").splitlines()
    if not paths or not all(re.fullmatch(r"/music/[0-9a-f]{1,24}\.(mp3|wav)", p) for p in paths):
        raise ValueError("Invalid queue")
    previous = cursor.read_text() if cursor.exists() else ""
    index = (paths.index(previous) + 1) % len(paths) if previous in paths else 0
    cursor.write_text(paths[index])
    return paths[index]


if __name__ == "__main__":
    print(choose(Path("/music/rotation.m3u"), Path("/tmp/musicx-last")), end="")
