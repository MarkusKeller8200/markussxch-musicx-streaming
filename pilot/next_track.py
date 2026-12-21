"""Resolve one immutable media path from the latest atomic playlist."""
from pathlib import Path
import re
import json
import os


def choose(playlist, cursor):
    paths = playlist.read_text(encoding="utf8").splitlines()
    if not paths or not all(re.fullmatch(r"/music/[0-9a-f]{1,24}\.(mp3|wav)", p) for p in paths):
        raise ValueError("Invalid queue")
    previous = cursor.read_text() if cursor.exists() else ""
    index = (paths.index(previous) + 1) % len(paths) if previous in paths else 0
    current = paths[index]
    cursor.write_text(current)
    if os.getenv("MUSICX_STATION") not in ("MusiCX Smart", "MusiCX Check"):
        return current
    carry = cursor.with_suffix(".json")
    try:
        incoming = json.loads(carry.read_text()) if carry.exists() else {}
        if incoming.get("next") != current:
            incoming = {}
        plan = json.loads(playlist.with_name("mix.json").read_text())
        outgoing = plan.get(current,{})
        if outgoing.get("next") != paths[(index+1)%len(paths)]:
            outgoing = {}
        tags = {"liq_fade_in":incoming.get("startFade",4),
                "liq_fade_out":outgoing.get("fade",4),
                "liq_cross_start_duration":incoming.get("startFade",4),
                "liq_cross_end_duration":outgoing.get("fade",4)}
        if incoming.get("start"):
            tags["liq_cue_in"] = incoming["start"]
        if outgoing.get("end"):
            tags["liq_cue_out"] = outgoing["end"]
        if not all(isinstance(v,(int,float)) and 0 < v < 86400 for v in tags.values()):
            return current
        carry.write_text(json.dumps(outgoing))
        return "annotate:" + ",".join(f'{k}="{v:.5f}"' for k,v in tags.items()) + ":" + current
    except (OSError, ValueError, AttributeError, TypeError):
        return current


if __name__ == "__main__":
    print(choose(Path("/music/rotation.m3u"), Path("/tmp/musicx-last")), end="")
