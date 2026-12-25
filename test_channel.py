"""Independent local radio worker. stdout is a single uninterrupted MP3 encoder."""
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import rolling
import shadow_mix
import smartmix

stopping = threading.Event()


def counters():
    """Account for Node and FFmpeg as well as the worker on Windows."""
    if os.name != "nt":
        import resource
        def sample():
            r = resource.getrusage(resource.RUSAGE_CHILDREN)
            return time.process_time()+r.ru_utime+r.ru_stime, None
        return sample
    import ctypes as c
    k = c.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = c.c_void_p
    job = c.c_void_p(k.CreateJobObjectW(None,None))
    if not job or not k.AssignProcessToJobObject(job,c.c_void_p(-1)):
        return lambda: (None,None)
    # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION and EXTENDED_LIMIT_INFORMATION
    def sample():
        times = (c.c_longlong*6)()
        limits = (c.c_size_t*(18 if c.sizeof(c.c_void_p)==8 else 28))()
        ok = k.QueryInformationJobObject(job,1,c.byref(times),c.sizeof(times),None)
        mem = k.QueryInformationJobObject(job,9,c.byref(limits),c.sizeof(limits),None)
        return ((times[0]+times[1])/1e7 if ok else None,
                round(limits[-1]/1048576,1) if mem else None)
    return sample


def report(**data):
    print(json.dumps(data,ensure_ascii=True),file=sys.stderr,flush=True)


def prepare(a,b,folder,sample):
    from dashboard import mix_policy
    begin = time.monotonic()
    cpu,_ = sample()
    mode = mix_policy()["mode"]
    def standard_mix():
        return dict(pair=dict(end=a["ms"]/1000,start=0,fade=4,next=smartmix.media(b)))

    standard_reason = None
    try:
        pairs = json.loads((folder/"mix.json").read_text())
        cache = json.loads(smartmix.CACHE.read_text())
        x,y = cache[a["id"]],cache[b["id"]]
        if not isinstance(pairs,dict):
            raise ValueError()
        key = smartmix.media(a)
        if key not in pairs and mode in ("adaptive","prefer") and x and y:
            # Recheck the planner before treating an absent entry as intentional.
            # Missing cache data, stale pairs and missing expected cues stay errors.
            if smartmix.planned(a,b,x,y) is None:
                _,reason = smartmix.decision(a,b,x,y)
                standard_reason = reason or "Kein sicherer Sync-Plan"
        if standard_reason:
            mix = standard_mix()
        else:
            pair = pairs[key]
            if pair["next"] != smartmix.media(b):
                raise ValueError()
            mix = dict(pair=pair,analysis=x,nextAnalysis=y)
    except (KeyError,ValueError,TypeError,OSError,AttributeError,ArithmeticError,IndexError):
        mix = standard_mix()
    info = dict(current=a,queue=[b],mix=mix)
    try:
        detail,pcm = shadow_mix.render(info,"classic" if standard_reason else mode,raw=True)
        if standard_reason:
            detail.update(reason=standard_reason,failed=False)
        if not pcm or len(pcm)%8:
            raise ValueError("incomplete stereo frame")
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError):
        info["mix"] = standard_mix()
        detail,pcm = shadow_mix.render(info,"classic",raw=True)
        detail["reason"] = "Ersatzblende nach Fehler"
        detail["failed"] = True
    if not pcm or len(pcm)%8:
        raise ValueError("PCM")
    for key in ("cue","energyCue","phraseBars"):
        if key in info["mix"]["pair"]:
            detail[key] = info["mix"]["pair"][key]
    end,ram = sample()
    detail.update(titles=[a["title"],b["title"]],ids=[a["id"],b["id"]],policy=mode,
                  bpm=[a.get("bpm"),b.get("bpm")],seconds=round(time.monotonic()-begin,2),
                  cpuSeconds=round(end-cpu,2) if cpu is not None and end is not None else None,
                  peakMiB=ram,stamp=str(time.time_ns()))
    return detail,pcm


def schedule(tracks,folder,sample,offset=0,resume=None):
    detail,pcm = prepare(*tracks[:2],folder,sample)
    origin = detail["end"]-detail["fade"]
    start = resume if resume is not None else max(0,origin-24)
    # Publish the next pair before the current tempo ramp has ended.
    try:
        cache = json.loads(smartmix.CACHE.read_text())
    except (OSError,ValueError):
        cache = {}
    fields = ("id","title","artist","ms","bpm","key","cover","grid","cues","outro_ms")
    visible = [{k:t[k] for k in fields if k in t} for t in tracks[:4]]
    analysis = [cache.get(t["id"]) for t in tracks[:2]]
    report(event="timeline",tracks=visible,analysis=analysis,plan=detail,
           zero=offset/352800+origin-start)
    return detail,pcm


def body(pipe,path,start,stop):
    if stop<=start:
        return 0
    size = 0
    cmd = [shadow_mix.decoder(),"-nostdin","-v","error","-threads","1",
           "-i",str(path),"-af",f"asetpts=N/SR/TB,atrim=start={start}:end={stop},asetpts=PTS-STARTPTS,volume=0.55","-ar","44100",
           "-ac","2","-f","f32le","pipe:1"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as reader:
        try:
            while chunk := reader.stdout.read(65536):
                pipe.write(chunk)
                size += len(chunk)
            if reader.wait():
                raise ValueError("Lesefehler")
        finally:
            if reader.poll() is None:
                reader.kill()
    return size


def run():
    sample = counters()
    from dashboard import live_info
    live = live_info()
    plan = rolling.load()
    folder = Path(plan["folder"]).resolve()
    tracks = plan["tracks"]
    index = next(i for i,t in enumerate(tracks) if t["id"]==live["current"]["id"])
    tracks = tracks[index:]
    cmd = [shadow_mix.decoder(),"-nostdin","-v","error","-re","-f","f32le","-ar","44100",
           "-ac","2","-i","pipe:0","-threads","1","-c:a","libmp3lame","-reservoir","0",
           "-b:a","192k","-write_xing","0","-f","mp3","pipe:1"]
    with ThreadPoolExecutor(1) as pool, subprocess.Popen(cmd,stdin=subprocess.PIPE,
            stdout=sys.stdout.buffer,stderr=subprocess.DEVNULL) as encoder:
        def shutdown():
            os.read(sys.stdin.fileno(),1)
            stopping.set()
            if encoder.poll() is None:
                encoder.kill()
        threading.Thread(target=shutdown,daemon=True).start()
        def monitor():
            last,_ = sample()
            while encoder.poll() is None:
                time.sleep(5)
                current,peak = sample()
                if current is not None and last is not None:
                    report(event="load",core=round((current-last)*20,1),peakMiB=peak)
                last = current
        threading.Thread(target=monitor,daemon=True).start()
        pending = pool.submit(schedule,tracks,folder,sample)
        resume = None
        total = 0
        while len(tracks)>=2:
            a,b = tracks[:2]
            detail,pcm = pending.result()
            origin = detail["end"]-detail["fade"]
            lead = min(4,origin)
            start = resume if resume is not None else max(0,origin-24)
            if start>origin-lead:
                raise ValueError("Zu wenig Platz")
            report(event="plan",**detail)
            total += body(encoder.stdin,folder/(a["id"]+".mp3"),start,origin-lead)
            resume = detail["resume"]
            tracks = tracks[1:]
            if len(tracks)<8:
                fresh = rolling.load()
                if Path(fresh["folder"]).resolve()==folder:
                    for i,t in enumerate(fresh["tracks"]):
                        if t["id"]==b["id"] and len(fresh["tracks"])-i>len(tracks):
                            tracks = fresh["tracks"][i:]
                            break
            if len(tracks)>1:
                pending = pool.submit(schedule,tracks,folder,sample,total+len(pcm),resume)
            report(event="mix",stamp=detail["stamp"],offset=round(total*24000/352800))
            encoder.stdin.write(pcm)
            total += len(pcm)
            encoder.stdin.flush()
            report(event="played",stamp=detail["stamp"])
            del pcm


if __name__=="__main__":
    try:
        run()
    except Exception as error:
        if not stopping.is_set():
            report(event="error",kind=type(error).__name__)
