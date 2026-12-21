"""Local pilot launcher. No persistent credentials or host music mounts."""
import argparse
import array
import os
import secrets
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def frequencies(samples):
    found = set()
    for pos in range(0, len(samples) - 4000, 4000):
        block = samples[pos:pos + 4000]
        if max(block) - min(block) < 500:
            continue
        hz = sum(a <= 0 < b for a, b in zip(block, block[1:])) * 2
        for expected in (440, 660):
            if abs(hz - expected) <= 8:
                found.add(expected)
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["up", "down", "test", "config"])
    args = parser.parse_args()
    test = args.action == "test"
    port = 18001 if test else 18000
    project = "musicx-check-" + secrets.token_hex(4) if test else "musicx-pilot"
    env = dict(os.environ, MUSICX_SOURCE=secrets.token_hex(24), MUSICX_PORT=str(port))
    url = f"http://127.0.0.1:{port}/musicx.mp3"

    def compose(*cmd, **kwargs):
        return subprocess.run(["docker", "compose", "-f", "compose.yaml", "-p", project, *cmd],
                              cwd=ROOT, env=env, check=True, **kwargs)

    if args.action == "config":
        compose("config", "--quiet")
    elif args.action == "down":
        compose("down")
    elif not test:
        compose("up", "--build", "-d", "--wait", "--wait-timeout", "120")
        print(url)
    else:
        try:
            compose("up", "--build", "-d", "--wait", "--wait-timeout", "120")
            port_info = compose("port", "icecast", "8000", capture_output=True, text=True)
            if port_info.stdout.strip() != f"127.0.0.1:{port}":
                raise RuntimeError("Incorrect port binding")
            client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with client.open(url, timeout=15) as stream:
                if stream.headers.get_content_type() != "audio/mpeg":
                    raise RuntimeError("Expected MP3")
                audio = stream.read(192000)
            data = compose("exec", "-T", "liquidsoap", "ffmpeg", "-v", "error",
                           "-f", "mp3", "-i", "pipe:0", "-ar", "8000", "-ac", "1",
                           "-f", "s16le", "pipe:1", input=audio, stdout=subprocess.PIPE,
                           timeout=30).stdout
            pcm = array.array("h", data)
            if sys.byteorder != "little":
                pcm.byteswap()
            if len(pcm) < 7 * 8000 or frequencies(pcm) != {440, 660}:
                raise RuntimeError("Audio too short or test tones missing")
            print(f"OK: {len(pcm)/8000:.2f} s MP3, 440 + 660 Hz, loopback only")
        except Exception:
            compose("logs", "--tail", "40")
            raise
        finally:
            compose("down")


if __name__ == "__main__":
    main()
