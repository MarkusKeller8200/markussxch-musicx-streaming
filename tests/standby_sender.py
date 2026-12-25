"""Run only in the disposable Compose test. No Core access or shared sender state."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile

from radio_files import decoder
from station_api import digest
from station_node import Sender, broadcast


class PlanComplete(Exception):
    pass


class Standby(Sender):
    def take(self, now):
        if self.radio.state["sequence"] == 2:
            raise PlanComplete()
        return super().take(now)


def prepare(root):
    node = Standby(root, "standby")
    entries = []
    for hz in (880, 990):
        audio = subprocess.check_output(
            [decoder(), "-nostdin", "-v", "error", "-f", "lavfi", "-i",
             f"sine=frequency={hz}:duration=10", "-b:a", "192k", "-f", "mp3", "pipe:1"],
            timeout=15)
        sha = digest(audio)
        (root/(sha+".mp3")).write_bytes(audio)
        entries.append(dict(track_id=f"tone{hz}", entry_id=f"test{hz}", sha256=sha,
                            title=f"Test {hz}", in_ms=0, out_ms=8500, overlap_next_ms=0))
    node.radio.submit(dict(schema_version="0.1", station_id="standby", revision=1,
                           starts_at=datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                           entries=entries))
    return node


if __name__ == "__main__":
    if os.getenv("MXT_STANDBY_TRIAL") != "isolated":
        raise SystemExit("Only for the isolated CI project")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        os.environ["MXT_STATION_DIR"] = folder
        (root/"station.json").write_text(json.dumps({"name": "Standby test"}))
        node = prepare(root)
        try:
            broadcast(node)
        except PlanComplete:
            assert node.radio.state["sequence"] == 2 and not node.radio.state["fallback"]
            print("Standby plan completed on the shared mount", flush=True)
