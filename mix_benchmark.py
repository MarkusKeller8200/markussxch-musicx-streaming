"""Offline comparison on the same synthetic plan. Never connects to Icecast."""
import argparse
import json
import os
from pathlib import Path
import time
import tracemalloc
from unittest.mock import patch

import pilot_fixture
import publish_plan
from station_api import Core, atomic_bytes, digest, encode
from station_node import crossfade, pcm, samples


def simple(old,new):
    if len(old)!=len(new) or not old or len(new)%2:
        raise ValueError("stereo required")
    frames=len(old)//2
    for i in range(frames):
        t=i/max(1,frames-1)
        for j in (2*i,2*i+1):
            new[j]=round(old[j]*(1-t)+new[j]*t)
    return new.tobytes()


def render(folder, mode, pair, old, new):
    """Only one operation consumes the overlap, even on a missing or stale hit."""
    if mode=="simple":
        return simple(old,new),"simple"
    if mode=="live" or (mode=="hybrid" and len(new)<2*samples(3000)):
        return crossfade(old,new),"live"
    key=digest(encode(["pcm-v1",pair,digest(old.tobytes()),digest(new.tobytes())]))
    path=folder/(key+".pcm")
    if mode=="prepare":
        body=crossfade(old,new)
        atomic_bytes(path,digest(key.encode()+body).encode()+body)
        return body,"prepare"
    if mode not in ("prepared","hybrid"):
        raise ValueError("mode")
    try:
        with path.open("rb") as stream:
            check=stream.read(64)
            body=stream.read(len(new)*2+1)
        if len(body)==len(new)*2 and check==digest(key.encode()+body).encode():
            return body,"hit"
    except OSError:
        pass
    return simple(old,new),"fallback"


def compare(root,entries,mode,write=None):
    tail=b""
    rows=[]
    length=0
    scheduled_ms=0
    previous=None
    import hashlib
    result=hashlib.sha256()
    for entry in entries:
        def mix(old,new):
            before=time.process_time()
            start=time.monotonic()
            body,kind=render(root,mode,[previous,entry],old,new)
            offset = length//4-samples(scheduled_ms)
            rows.append(dict(method=kind,offset_frames=offset,wall_ms=round((time.monotonic()-start)*1000,2),
                             cpu_ms=round((time.process_time()-before)*1000,2)))
            return body
        stream=pcm(root,entry,tail,mixer=mix)
        while True:
            try:
                block=next(stream)
                if write is not None:
                    write(block)
                result.update(block)
                length+=len(block)
            except StopIteration as stop:
                tail=stop.value
                break
        scheduled_ms+=entry["out_ms"]-entry["in_ms"]-entry["overlap_next_ms"]
        previous=entry
    expected=sum(samples(e["out_ms"]-e["in_ms"])-samples(e["overlap_next_ms"]) for e in entries)
    if len(tail)!=4*samples(entries[-1]["overlap_next_ms"]) or length!=expected*4:
        raise ValueError("lost or duplicated samples")
    return dict(mode=mode,bytes=length,checksum=result.hexdigest(),mixes=rows,
                cache_bytes=sum(f.stat().st_size for f in root.glob("*.pcm")))


def fixture(root):
    pilot_fixture.generate(root)
    keys={name:str(i)*48 for i,name in enumerate(("worker","sender","admin"))}
    data=root/"data"
    data.mkdir()
    core=Core(data,"local",keys)
    def fetch(method,path,body,role):
        code,reply=core.dispatch(method,path,"Bearer "+keys[role],body)
        if code!=200:
            raise ValueError(code,path.split("/")[2])
        return reply
    with patch.dict(os.environ,MXT_STATION="local",MXT_JOBS=str(root/"jobs"),MXT_KIB_S="0"):
        plan=publish_plan.build(root/"music",fetch,lambda **kw:None)
    entries=plan["entries"][:4]
    # Include one short transition to exercise the live branch of hybrid mode.
    entries[0]["overlap_next_ms"]=min(2000,entries[0]["overlap_next_ms"])
    entries[-1]["overlap_next_ms"]=0
    return data,entries


def run(root, profile=False):
    data,entries=fixture(root)
    rows=[]
    for mode in ("live","prepare","prepared","hybrid","simple"):
        if profile:
            from mix_profile import Profile
            with Profile() as stats:
                row=compare(data,entries,mode)
            row.update(stats.summary())
        else:
            row=compare(data,entries,mode)
        # Keep allocator instrumentation outside the timing pass.
        tracemalloc.start()
        try:
            compare(data,entries[:2],mode)
            row["first_pair_python_peak"]=tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        print(json.dumps(row),flush=True)
        rows.append(row)
    if len({r["checksum"] for r in rows[:-1]})!=1:
        raise ValueError("prepared result differs from live")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("new_folder",type=Path)
    parser.add_argument("--profile",action="store_true",help="Sample CPU and resident memory of Python only")
    args=parser.parse_args()
    run(args.new_folder,args.profile)
