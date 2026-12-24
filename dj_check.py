"""Exercise the DJ override using synthetic tracks only."""
import math
import json
from pathlib import Path
import struct
import wave


MARKS = (1.25, 2.5, 4.5)
MP3_TRIALS_MS = (0, 20, 0, 20)


def marker(tone):
    # Separate frequencies identify each deck even during a shared fade.
    hz = 1600 if tone == 440 else 2400
    return b"".join(struct.pack("<h", int(2800 * math.sin(math.pi*n/5292)**2 *
                   math.sin(math.tau*hz*n/44100))) * 2 for n in range(5292))


def fixture(folder, encode=None):
    folder = Path(folder)
    folder.chmod(0o755)
    ext = "mp3" if encode else "wav"
    cue = .57321 if encode else 2
    end = 13.91678 if encode else 14
    fade = 32 * 60 / 127 if encode else 6
    if encode:
        end += 10
    for tone in (440, 660):
        path = folder / f"{tone}.wav"
        with wave.open(str(path), "wb") as f:
            f.setparams((2, 2, 44100, 0, "NONE", "PCM"))
            second = b"".join(struct.pack("<h", int(4000 * math.sin(math.tau * tone * n / 44100))) * 2
                              for n in range(44100))
            guard = b"".join(struct.pack("<h", int(6000 * math.sin(math.tau * 1100 * n / 44100))) * 2
                             for n in range(44100))
            pcm = bytearray(second * (28 if encode else 18))
            if tone == 660:
                n = int(cue * 44100) * 4
                pcm[:n] = (guard*2)[:n]
            stop = round(end * 44100) * 4
            pcm[stop:] = (guard*5)[:len(pcm)-stop]
            pulse = marker(tone)
            for at in marks(fade):
                pos = round(((end-fade if tone==440 else cue) + at - .06)*44100)*4
                for i in range(0, len(pulse), 4):
                    value = struct.unpack_from("<h",pcm,pos+i)[0] + struct.unpack_from("<h",pulse,i)[0]
                    struct.pack_into("<hh",pcm,pos+i,value,value)
            f.writeframes(pcm)
        if encode:
            path.with_suffix(".mp3").write_bytes(encode(path.read_bytes()))
    if encode:
        pairs = trial_pairs(folder, cue, end, fade)
    else:
        pairs = {f"/music/{a}.{ext}":dict(next=f"/music/{b}.{ext}", start=cue, end=end,
                                      fade=fade if a==440 else 2, startFade=fade if a==440 else 2) for a,b in [(440,660),(660,440)]}
    (folder / "mix.json").write_text(json.dumps(pairs))
    (folder / "rotation.m3u").write_text("\n".join(pairs)+"\n", encoding="utf8")


def trial_pairs(folder, cue, end, fade):
    # Unique IDs keep the cursor unambiguous. Only B's cue changes.
    pairs = {}
    for i, shift in enumerate(MP3_TRIALS_MS):
        for tone in (440, 660):
            (folder/f"{i}{tone}.mp3").write_bytes((folder/f"{tone}.mp3").read_bytes())
        pairs[f"/music/{i}440.mp3"] = dict(next=f"/music/{i}660.mp3", start=cue+shift/1000,
                                         end=end, fade=fade, startFade=fade)
        following = (i+1) % len(MP3_TRIALS_MS)
        pairs[f"/music/{i}660.mp3"] = dict(next=f"/music/{following}440.mp3", start=0,
                                         end=end, fade=2, startFade=2)
    return pairs


def marks(fade):
    return tuple(t*fade/6 for t in MARKS)


def timing(pcm, fade, repeats=1, *, step_ms=5):
    """Recover marker centres in the decoded 8 kHz stream, independent of startup latency."""
    if step_ms not in (1,5):
        raise ValueError("timing resolution")
    window = 60//step_ms
    stride = 8*step_ms
    def centres(freq):
        # 50 ms Fourier windows cancel the two steady tones exactly.
        kernel = [(math.cos(math.tau*freq*i/8000), math.sin(math.tau*freq*i/8000))
                  for i in range(400)]
        # Sliding complex sum, updated every 1 or 5 ms.
        re = im = 0.
        levels = []
        for i, v in enumerate(pcm):
            change = v - (pcm[i-400] if i >= 400 else 0)
            c,s = kernel[i%400]
            re += change*c
            im += change*s
            if i >= 399 and i%stride == stride-1:
                levels.append(math.hypot(re,im)/200)
        if step_ms == 1:
            # Average one 5 ms cycle of inter-marker leakage before localising peaks.
            levels = [sum(levels[i:i+5])/5 for i in range(len(levels)-4)]
        peaks = []
        for j in range(window,len(levels)-window):
            if levels[j] > 150 and levels[j] == max(levels[j-window:j+window+1]):
                if not peaks or j-peaks[-1] > 2*window:
                    peaks.append(j)
        return peaks
    a, b = centres(1600), centres(2400)
    expected = marks(fade)
    for peaks in (a,b):
        if len(peaks) != repeats*len(expected) or any(
                abs((peaks[k+j]-peaks[k])*step_ms/1000 - (t-expected[0])) > .04
                for k in range(0,len(peaks),len(expected)) for j,t in enumerate(expected)):
            raise RuntimeError(f"Missing or ambiguous timing markers: {a}, {b}")
    return [(right-left)*step_ms for left,right in zip(a,b)]


def trial_summary(offsets):
    if len(offsets) != len(MARKS)*len(MP3_TRIALS_MS):
        raise ValueError("Incomplete timing trial")
    groups = {0: [], 20: []}
    for i, shift in enumerate(MP3_TRIALS_MS):
        row = offsets[i*len(MARKS):(i+1)*len(MARKS)]
        groups[shift].append(row)
    baseline, adjusted = groups[0], groups[20]
    better = all(max(map(abs, b)) < min(map(abs, a)) for a,b in zip(baseline,adjusted))
    return dict(baseline=baseline, adjusted=adjusted, improved=better)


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
