"""Use only the service credentials prepared by the NAS importer."""
import json
import os
from pathlib import Path
import sys

if __name__ == "__main__":
    directory, script = {
        "core": ("/auth", "station_api.py"),
        "sender": ("/emergency", "station_node.py"),
    }[sys.argv[1]]
    os.environ.update(json.loads((Path(directory)/"keys.json").read_text()))
    os.execl(sys.executable, sys.executable, script)
