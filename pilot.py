"""Local pilot launcher. No persistent credentials or host music mounts."""
import argparse
import array
import os
import secrets
import subprocess
import sys
import tempfile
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
    parser.add_argument("action", choices=["up", "down", "test", "config", "dj", "radio", "smart", "rehearse", "adaptive"])
    args = parser.parse_args()
    if args.action in ("rehearse", "adaptive"):
        import adaptive_main
        adaptive_main.run(args.action == "adaptive")
        return
    test = args.action == "test"
    port = 18001 if test else 18000
    project = "musicx-check-" + secrets.token_hex(4) if test else "musicx-pilot"
    env = dict(os.environ, MUSICX_SOURCE=secrets.token_hex(24), MUSICX_PORT=str(port))
    url = f"http://127.0.0.1:{port}/musicx.mp3"

    files = ["-f", "compose.yaml"]
    if args.action in ("dj", "radio", "smart"):
        if args.action == "smart":
            from smartmix import bootstrap as stage
            env["MUSICX_STATION"] = "MusiCX Smart"
        elif args.action == "radio":
            from rolling import prepare as stage
            env["MUSICX_STATION"] = "MusiCX Radio"
        else:
            from autodj import stage
        env["MUSICX_DJ_DIR"] = str(stage())
        files.extend(["-f", "compose.dj.yaml"])

    def compose(*cmd, **kwargs):
        return subprocess.run(["docker", "compose", *files, "-p", project, *cmd],
                              cwd=ROOT, env=env, check=True, **kwargs)

    if args.action == "config":
        compose("config", "--quiet")
    elif args.action == "down":
        compose("down")
    elif not test:
        try:
            compose("up", "--build", "-d", "--wait", "--wait-timeout", "120")
        except subprocess.CalledProcessError:
            if args.action in ("dj", "radio", "smart"):
                print("Auto-DJ nicht bereit. Testsignal wiederherstellen.")
                compose("logs", "--tail", "20", "liquidsoap")
                del files[2:]
                compose("up", "-d", "--wait", "--wait-timeout", "120")
            raise
        print(url)
    else:
        import dj_check
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as encoded:
            run_check(compose, port, url, False, prepare=encoded)
            dj_check.fixture(tmp)
            env["MUSICX_STATION"] = "MusiCX Check"
            files.extend(["-f", "compose.dj.yaml"])
            env["MUSICX_DJ_DIR"] = tmp
            run_check(compose, port, url, True)
            env["MUSICX_DJ_DIR"] = encoded
            run_check(compose, port, url, True, compressed=True)


def run_check(compose, port, url, dj, prepare=None, compressed=False):
    try:
        compose("up", "--build", "-d", "--wait", "--wait-timeout", "120")
        port_info = compose("port", "icecast", "8000", capture_output=True, text=True)
        if port_info.stdout.strip() != f"127.0.0.1:{port}":
            raise RuntimeError("Incorrect port binding")
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with client.open(url, timeout=15) as stream:
            if stream.headers.get_content_type() != "audio/mpeg":
                raise RuntimeError("Expected MP3")
            # Each additional A/B cycle lasts about 30.14 s including both fades.
            audio = stream.read(120*24000 if compressed else 384000 if dj else 192000)
        data = compose("exec", "-T", "liquidsoap", "ffmpeg", "-v", "error",
                       "-f", "mp3", "-i", "pipe:0", "-ar", "8000", "-ac", "1",
                       "-f", "s16le", "pipe:1", input=audio, stdout=subprocess.PIPE,
                       timeout=30).stdout
        pcm = array.array("h", data)
        if sys.byteorder != "little":
            pcm.byteswap()
        if len(pcm) < 7 * 8000 or frequencies(pcm) != {440, 660}:
            raise RuntimeError("Audio too short or test tones missing")
        if prepare:
            from dj_check import fixture
            def encode(wav):
                return compose("exec", "-T", "liquidsoap", "ffmpeg", "-v", "error",
                               "-i", "pipe:0", "-codec:a", "libmp3lame", "-b:a", "192k",
                               "-f", "mp3", "pipe:1", input=wav, stdout=subprocess.PIPE,
                               timeout=30).stdout
            fixture(prepare, encode)
        if dj:
            from dj_check import MP3_TRIALS_MS, overlap, timing, trial_summary
            fade = 32*60/127 if compressed else 6
            offsets = timing(pcm, fade, len(MP3_TRIALS_MS) if compressed else 1)
            print(f"Auto-DJ {fade:.3f} s: deck B minus A (ms) {offsets}", flush=True)
            fine = timing(pcm,fade,len(MP3_TRIALS_MS) if compressed else 1,step_ms=1)
            print("1 ms raster:",fine,flush=True)
            if compressed:
                print("Cue +20 ms:", trial_summary(offsets), flush=True)
            seconds = overlap(pcm)
            print(f"Auto-DJ overlap: {seconds:.1f} s")
            if seconds < .7*fade:
                raise RuntimeError("Crossfade not detected")
            if max(map(abs,offsets+fine)) > 40:
                raise RuntimeError("Deck timing error above 40 ms")
        print(f"OK: {len(pcm)/8000:.2f} s MP3, 440 + 660 Hz, loopback only")
    except Exception:
        compose("logs", "--tail", "40")
        raise
    finally:
        compose("down")


if __name__ == "__main__":
    main()
