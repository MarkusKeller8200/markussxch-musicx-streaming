"""Optional local Icecast signal observer. Never writes or restarts the stream."""
from array import array
from http.client import HTTPConnection, HTTPException
import json
import math
import os
import subprocess
import sys
import tempfile
import time

from radio_files import decoder
import music_library
import telemetry

STATE = music_library.CACHE.with_name("signal-watch.json")
WINDOW = 48000  # about two seconds at 192 kbit/s
RATE = 8000
LIMIT = 10


def decode(chunk):
    result = subprocess.run(
        [decoder(), "-nostdin", "-v", "error", "-f", "mp3", "-i", "pipe:0",
         "-ar", str(RATE), "-ac", "2", "-f", "s16le", "pipe:1"],
        input=chunk, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5)
    if result.returncode or len(result.stdout) < RATE * 2:
        raise ValueError("no usable audio")
    samples = array("h", result.stdout)
    if sys.byteorder != "little":
        samples.byteswap()
    rms = math.sqrt(sum(x*x for x in samples) / len(samples))
    return len(samples) / (2 * RATE), rms < 104  # about -50 dBFS


class Observer:
    def __init__(self):
        self.quiet = 0
        self.lost = self.bad = None

    def observe(self, now, connected, audio=None):
        if not connected:
            self.quiet = 0
            self.bad = None
            if self.lost is None:
                self.lost = now
            return "offline" if now-self.lost >= LIMIT else "reconnecting"
        self.lost = None
        if audio is None:
            self.quiet = 0
            if self.bad is None:
                self.bad = now
            return "undecodable" if now-self.bad >= LIMIT else "checking"
        self.bad = None
        duration, silent = audio
        self.quiet = self.quiet + duration if silent else 0
        return "silent" if self.quiet >= LIMIT else "quiet" if silent else "sound"


def publish(status):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=STATE.parent, delete=False) as out:
        json.dump(dict(time=int(time.time()), status=status), out)
    os.replace(out.name, STATE)
    print(time.strftime("%H:%M:%S"), status, flush=True)


def main():
    if not decoder():
        raise SystemExit("FFmpeg fehlt. Bitte MUSICX_FFMPEG setzen.")
    try:
        subprocess.run([decoder(), "-version"], check=True, stdout=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.SubprocessError):
        raise SystemExit("FFmpeg startet nicht. Bitte MUSICX_FFMPEG prüfen.")
    observer = Observer()
    while True:
        connection = HTTPConnection("127.0.0.1", 18000, timeout=5)
        response = None
        try:
            connection.request("GET", "/musicx.mp3", headers={"User-Agent": "MusiCX-Signalcheck"})
            response = connection.getresponse()
            if response.status != 200:
                raise OSError("mount unavailable")
            with telemetry.connection(probe=True) as heartbeat:
                while True:
                    deadline = time.monotonic() + 8
                    chunk = bytearray()
                    while len(chunk) < WINDOW:
                        part = response.read1(WINDOW-len(chunk))
                        if not part or time.monotonic() > deadline:
                            raise OSError("stream interrupted")
                        chunk.extend(part)
                    try:
                        audio = decode(bytes(chunk))
                    except (ValueError, subprocess.TimeoutExpired):
                        audio = None
                    publish(observer.observe(time.monotonic(), True, audio))
                    heartbeat()
        except (HTTPException, OSError):
            publish(observer.observe(time.monotonic(), False))
        finally:
            if response is not None:
                response.close()
            connection.close()
        time.sleep(2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        publish("stopped")
