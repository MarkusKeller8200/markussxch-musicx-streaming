"""Create a blinded listening set from the isolated benchmark tones only."""
import argparse
import array
import csv
import io
import math
from pathlib import Path
import secrets
import tempfile
import wave

from mix_benchmark import compare, fixture, samples


def levels(data):
    pcm = array.array("h", data)
    rms = math.sqrt(sum(x*x for x in pcm)/len(pcm))
    return (round(20*math.log10(rms/32768), 2) if rms else None,
            max(map(abs, pcm)), sum(x in (-32768,32767) for x in pcm))


def clips(root, entries, mode):
    stream = io.BytesIO()
    report = compare(root, entries, mode, stream.write)
    raw = stream.getvalue()
    start = 0
    for entry, result in zip(entries[:-1], report["mixes"], strict=True):
        overlap = entry["overlap_next_ms"]
        start += entry["out_ms"]-entry["in_ms"]-overlap
        first = samples(start)*4
        last = first+samples(overlap)*4
        pad = samples(2000)*4
        if result["offset_frames"] or first<pad or last+pad>len(raw) or not overlap:
            raise ValueError("Transition not aligned or no context")
        yield raw[first-pad:last+pad], levels(raw[first:last])


def export(target, pairs):
    target.mkdir(exist_ok=False)
    with (target/"Bewertung.csv").open("x",encoding="utf-8-sig",newline="") as ballot, \
            (target/"Aufloesung.csv").open("x",encoding="utf-8-sig",newline="") as key:
        vote = csv.writer(ballot,delimiter=";")
        answer = csv.writer(key,delimiter=";")
        vote.writerow(["Übergang","Bevorzugt (A/B/gleich)","Lautstärkesprung","Klick oder Lücke","Bemerkung"])
        answer.writerow(["Datei","Verfahren","RMS dBFS","Peak absolut","Samples an Vollaussteuerung"])
        for i,pair in enumerate(pairs,1):
            a,b = pair
            if len(a[0])!=len(b[0]):
                raise ValueError("Mismatched duration")
            order = [("live / prepared / hybrid",a),("simple",b)]
            if secrets.randbelow(2):
                order.reverse()
            for letter,(name,(data,stats)) in zip("AB",order):
                filename = f"{i:02}-{letter}.wav"
                with wave.open(str(target/filename),"wb") as file:
                    file.setparams((2,2,44100,0,"NONE","not compressed"))
                    file.writeframes(data)
                answer.writerow([filename,name,*stats])
            vote.writerow([i,"","","",""])


def generate(target):
    with tempfile.TemporaryDirectory() as tmp:
        root,entries = fixture(Path(tmp)/"fixture")
        live = list(clips(root,entries,"live"))
        for mode in ("prepare","prepared","hybrid"):
            if list(clips(root,entries,mode))!=live:
                raise ValueError("Listen separately: different PCM for "+mode)
        export(target,zip(live,clips(root,entries,"simple"),strict=True))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_folder",type=Path)
    generate(parser.parse_args().new_folder)
