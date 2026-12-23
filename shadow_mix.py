"""Render a bounded stereo test window from the radio buffer, without publishing it."""
import json
import re
import subprocess
from pathlib import Path

import rolling
import smartmix
from stream_probe import decoder


def render(info, mode, raw=False):
    folder = Path(rolling.load()["folder"]).resolve()
    if folder.parent != rolling.STATE.parent.resolve() or not folder.name.startswith("radio-"):
        raise ValueError("Radiopuffer")
    tracks = [info["current"], info["queue"][0]]
    files = []
    for track in tracks:
        uid = track["id"]
        if not re.fullmatch("[a-f0-9]{1,24}", uid):
            raise ValueError("ID")
        path = (folder/(uid+".mp3")).resolve(strict=True)
        if path.parent != folder:
            raise ValueError("Pfad")
        files.append(str(path))
    mix = info["mix"]
    pair = mix["pair"]
    if pair.get("next") != smartmix.media(tracks[1]):
        raise ValueError("Titelwechsel")
    end, start, fade = (float(pair[key]) for key in ("end","start","fade"))
    if not (0 < fade <= 16 and fade <= end <= tracks[0]["ms"]/1000+.1
            and 0 <= start <= tracks[1]["ms"]/1000-fade):
        raise ValueError("Mixpunkte")
    ff = decoder()
    if not ff:
        raise ValueError("FFmpeg")
    encoder = ["-map_metadata","-1","-ac","2","-ar","44100","-b:a","192k","-f","mp3","pipe:1"]

    if raw:
        encoder = ["-ac","2","-ar","44100","-f","f32le","pipe:1"]

    def encode(args, pcm=None):
        return subprocess.run([ff,"-nostdin","-v","error",*args,*encoder],input=pcm,
                              capture_output=True,timeout=15,check=True).stdout

    detail = dict(mode="none", reason="Klassisch gewählt")
    if mode in ("adaptive","prefer"):
        try:
            analysis = [mix["analysis"],mix["nextAnalysis"]]
            job = dict(files=files, mode=mode, pair=pair, analysis=analysis,levelAware=True,
                       bounds=dict(length=tracks[0]["ms"]/1000,second=tracks[1]["ms"]/1000,
                                   limit=smartmix.outro_limit(tracks[0],analysis[0])))
            reply = subprocess.run(["node",str(Path(__file__).with_name("sync_audit.cjs")),ff,"--stereo"],
                                   input=json.dumps(job).encode(),capture_output=True,timeout=30,check=True)
            header, _, pcm = reply.stdout.partition(b"\n")
            detail = json.loads(header)
            if detail["mode"] in ("swap","blend"):
                if not pcm or len(pcm)%8 or len(pcm)>60*44100*8:
                    raise ValueError("PCM")
                if raw:
                    return detail, pcm
                audio = encode(["-f","f32le","-ar","44100","-ac","2","-i","pipe:0"],pcm)
                return detail, audio
        except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
            detail = dict(mode="none", failed=True, reason="Analyse oder Rendering fehlgeschlagen")
    lead = min(4,end-fade)
    args = []
    for path in files:
        args.extend(["-protocol_whitelist","file","-i",path])
    args.extend(["-filter_complex",
                 f"[0:a]asetpts=N/SR/TB,atrim=start={end-fade-lead}:end={end},asetpts=PTS-STARTPTS[a];"
                 f"[1:a]asetpts=N/SR/TB,atrim=start={start}:duration={fade+4},asetpts=PTS-STARTPTS[b];"
                 f"[a][b]acrossfade=d={fade}:c1=tri:c2=tri,volume=0.55"])
    audio = encode(args)
    if raw:
        detail.update(end=end,start=start,fade=fade,resume=start+len(audio)/352800-lead)
    return detail, audio
