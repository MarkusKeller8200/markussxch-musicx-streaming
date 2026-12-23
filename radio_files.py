"""Host-independent file operations for sender and controller."""
import os
from pathlib import Path
import shutil
import sys
import tempfile


def atomic(path, data):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf8") as out:
        out.write(data)
    try:
        os.replace(out.name, path)
    finally:
        Path(out.name).unlink(missing_ok=True)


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
