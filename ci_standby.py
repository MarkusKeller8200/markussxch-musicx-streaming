"""Observe two independent HTTP player clients during a controlled test handover."""
import array
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from threading import Event
import time


def observe(get, ready, stop):
    chunks = []
    connections = 0
    previous = None
    max_gap = 0
    started = time.monotonic()
    while not stop.is_set() and time.monotonic()-started < 125:
        try:
            with get(18082, "/musicx.mp3") as response:
                first = True
                while not stop.is_set():
                    chunk = response.read(4096)
                    if not chunk:
                        break
                    now = time.monotonic()
                    if now-started > 125:
                        raise TimeoutError("standby measurement expired")
                    if first:
                        connections += 1
                        first = False
                    if previous is not None:
                        max_gap = max(max_gap, now-previous)
                    previous = now
                    chunks.append(chunk)
                    ready.set()
        except (HTTPException, OSError):
            pass
        if not stop.is_set():
            stop.wait(.25)
    return b"".join(chunks), connections, max_gap


def verify(compose, recording, number):
    data, connections, gap = recording
    pcm = compose("exec", "-T", "player", "ffmpeg", "-v", "error", "-f", "mp3",
                  "-i", "pipe:0", "-ac", "1", "-ar", "8000", "-f", "s16le",
                  "pipe:1", data=data, capture=True)
    samples = array.array("h", pcm)
    quiet = longest = 0
    for offset in range(0, len(samples)-159, 160):
        block = samples[offset:offset+160]
        quiet = quiet+20 if max(map(abs, block)) < 104 else 0
        longest = max(longest, quiet)
    # Ignore mixed boundaries. Find at least one full second of each test tone in order.
    stages = [(330,), (880,), (990,), (440, 660)]
    matched = []
    for offset in range(0, len(samples)-7999, 8000):
        window = samples[offset:offset+8000]
        hz = sum(a <= 0 < b for a, b in zip(window, window[1:]))
        if max(window)-min(window) > 500 and any(abs(hz-target) < 15 for target in stages[len(matched)]):
            matched.append(hz)
            if len(matched) == len(stages):
                break
    print(f"Standby client {number}: tones={matched}, reconnects={connections-1}, "
          f"max_block_gap_s={gap:.3f}, quiet_ms={longest}", flush=True)
    assert len(matched) == len(stages), "missing standby or recovered primary audio"


def trial(compose, get, status, root, before):
    # ci_standalone stopped the primary and verified the independent Liquidsoap reserve.
    if compose("ps", "--status", "running", "-q", "sender", capture=True).strip():
        raise RuntimeError("primary still running")
    if not status().get("fallback"):
        raise RuntimeError("unconfirmed handover")
    ready = [Event(), Event()]
    stop = Event()
    with ThreadPoolExecutor(max_workers=2) as pool:
        recordings = [pool.submit(observe, get, event, stop) for event in ready]
        try:
            if not all(event.wait(10) for event in ready):
                raise RuntimeError("listeners unavailable")
            time.sleep(3)
            compose("run", "--rm", "--no-deps", "-T", "-e", "MXT_STANDBY_TRIAL=isolated",
                    "sender", "python3", "-", data=(root/"tests/standby_sender.py").read_bytes())
            # The one-shot process has exited, releasing its connection before the primary starts.
            time.sleep(3)
            start = time.monotonic()
            compose("start", "sender")
            for _ in range(35):
                time.sleep(2)
                s = status()
                if s.get("title") in ("Tone440", "Tone660") and s["services"]["next_at"] > before:
                    print(f"Primary visible after {time.monotonic()-start:.2f} s", flush=True)
                    time.sleep(7)
                    break
            else:
                raise RuntimeError("Sender failed to recover")
        finally:
            stop.set()
        for number, future in enumerate(recordings, 1):
            verify(compose, future.result(), number)
