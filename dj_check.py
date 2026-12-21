"""Exercise the DJ override using synthetic tracks only."""
import math
import json
from pathlib import Path
import struct
import wave


def fixture(folder):
    folder = Path(folder)
    folder.chmod(0o755)
    for tone in (440, 660):
        with wave.open(str(folder / f"{tone}.wav"), "wb") as f:
            f.setparams((2, 2, 44100, 0, "NONE", "PCM"))
            second = b"".join(struct.pack("<h", int(4000 * math.sin(math.tau * tone * n / 44100))) * 2
                              for n in range(44100))
            guard = b"".join(struct.pack("<h", int(6000 * math.sin(math.tau * 1100 * n / 44100))) * 2
                             for n in range(44100))
            f.writeframes((guard if tone==660 else second)*2 + second*12 + guard*4)
    pairs = {f"/music/{a}.wav":dict(next=f"/music/{b}.wav", start=2, end=14,
                                  fade=6 if a==440 else 2, startFade=6 if a==440 else 2) for a,b in [(440,660),(660,440)]}
    (folder / "mix.json").write_text(json.dumps(pairs))
    (folder / "rotation.m3u").write_text("/music/440.wav\n/music/660.wav\n", encoding="utf8")


def overlap(pcm):
    # Correlate 100 ms blocks with both tones at 8 kHz.
    waves = [[(math.cos(math.tau*f*n/8000), math.sin(math.tau*f*n/8000))
              for n in range(800)] for f in (440, 660, 1100)]
    both = run = 0
    for pos in range(0, len(pcm)-799, 800):
        block = pcm[pos:pos+800]
        def amplitude(waveform):
            a = sum(x*y[0] for x, y in zip(block, waveform))
            b = sum(x*y[1] for x, y in zip(block, waveform))
            return math.hypot(a, b) / 400
        if amplitude(waves[2]) > 130:
            raise RuntimeError("Cue boundaries ignored")
        run = run + 1 if min(map(amplitude, waves[:2])) > 300 else 0
        both = max(both, run)
    return both / 10
