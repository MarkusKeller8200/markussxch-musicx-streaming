"""Select the slow Docker audio check inside the existing Blueprint job."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def needs_audio(paths):
    # Keep this list narrow. dashboard/ui.js also supplies renderer logic.
    ui = {"dashboard/index.html", "dashboard/monitor.js", "dashboard/library.js"}
    return not paths or any(
        path not in ui
        and not re.fullmatch(r"dashboard/[^/]+\.css", path)
        and not path.endswith(".md")
        for path in paths
    )


def changed_paths(event, payload):
    if event == "pull_request":
        pr = payload["pull_request"]
        base, head = pr["base"]["sha"], pr["head"]["sha"]
        if pr["head"]["ref"].startswith("release/"):
            return None
        separator = "..."
    elif event == "push":
        base, head = payload["before"], payload["after"]
        separator = ".."
    else:
        return None
    if any(not re.fullmatch(r"[0-9a-f]{40}", sha) or sha == "0"*40 for sha in (base, head)):
        return None
    # Full checkout in pruefungen.yml. Include both sides of a rename.
    data = subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", "-z", base + separator + head, "--"]
    )
    return [path.decode("utf-8") for path in data.split(b"\0") if path]


def main():
    try:
        payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        paths = changed_paths(os.environ["GITHUB_EVENT_NAME"], payload)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, subprocess.CalledProcessError):
        paths = None
    if not needs_audio(paths):
        print("Nur Anzeige und Dokumentation geändert. Docker-Audiotest entfällt.")
        return 0
    print("Vollständiger Docker-Audiotest", flush=True)
    result = subprocess.call([sys.executable, "pilot.py", "test"])
    if result or os.getenv("GITHUB_ACTIONS") != "true" or not sys.platform.startswith("linux"):
        return result
    return subprocess.call([sys.executable, "ci_standalone.py"])


if __name__ == "__main__":
    sys.exit(main())
