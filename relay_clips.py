"""Prepare immutable local copies of the two approved jingles; never change the library."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import wave

import music_library
from radio_files import decoder
from relay_dispatch import WavClips
from relay_sequence import RATE, audible


def decode(entry, root):
    path = Path(entry["path"]).resolve(strict=True)
    if not path.is_relative_to(root) or path.suffix.lower()!=".mp3" or not path.is_file():
        raise ValueError("library path")
    def verify():
        stat = path.stat()
        if (stat.st_size!=entry["size"] or stat.st_mtime_ns!=entry["stamp"]
                or not 0<stat.st_size<=10000000):
            raise ValueError("library changed")
    verify()
    binary = decoder()
    if not binary:
        raise ValueError("decoder unavailable")
    try:
        raw = subprocess.run([binary,"-nostdin","-v","error","-xerror","-protocol_whitelist",
                              "file","-f","mp3","-i",str(path),"-map","0:a:0","-t","120.1",
                              "-ac","2","-ar",str(RATE),"-f","s16le","pipe:1"],
                             stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,check=True).stdout
    except subprocess.SubprocessError as exc:
        raise ValueError("decode failed") from exc
    verify()
    if not 0<len(raw)<=120*4*RATE or len(raw)%4 or not audible(raw):
        raise ValueError("invalid jingle")
    return raw


def prepare(rows, output):
    catalog = music_library.load()
    tracks = {t["id"]:t for t in catalog["tracks"]}
    prepared = {}
    for row in rows:
        if row["mode"]!="relay":
            continue
        for field in ("intro","outro"):
            info = row[field]
            key = info["id"]
            if not isinstance(key,str) or not re.fullmatch("[a-f0-9]{24}",key):
                raise ValueError("clip id")
            if key not in prepared:
                if len(prepared)>=64:
                    raise ValueError("too many jingles")
                if key in tracks:
                    raw = decode(tracks[key],Path(catalog["root"]).resolve(strict=True))
                else:
                    raw = WavClips(Path(os.environ["MXT_RELAY_FILE"]).parent/"clips")[key]
                digest = hashlib.sha256(raw).hexdigest()[:24]
                prepared[key] = (digest,(len(raw)*1000+4*RATE-1)//(4*RATE))
                if abs(prepared[key][1]-info["ms"])>1:
                    raise ValueError("jingle duration changed")
                output.mkdir(exist_ok=True)
                target = output/(digest+".wav")
                if target.exists():
                    if WavClips(output)[digest]!=raw:
                        raise ValueError("cached file changed")
                else:
                    with tempfile.NamedTemporaryFile(dir=output,delete=False) as file:
                        try:
                            with wave.open(file,"wb") as wav:
                                wav.setparams((2,2,RATE,0,"NONE",""))
                                wav.writeframes(raw)
                            file.close()
                            os.replace(file.name,target)
                        finally:
                            file.close()
                            Path(file.name).unlink(missing_ok=True)
            ident,ms = prepared[key]
            if abs(ms-info["ms"])>1:
                raise ValueError("jingle duration changed")
            row[field] = {"id":ident,"ms":ms}
        if row["intro"]["id"]==row["outro"]["id"]:
            raise ValueError("identical jingles")
