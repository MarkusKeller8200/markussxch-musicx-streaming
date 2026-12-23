"""Bounded listener test against an isolated local Docker pilot only."""
import argparse
import tempfile
from contextlib import contextmanager, nullcontext
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import shutil
import subprocess
import time
import threading
from urllib.request import build_opener, ProxyHandler

from radio_files import decoder


def cpu():
    snapshot = {}
    f = Path("/proc/stat")
    if f.exists():
        for line in f.read_text().splitlines():
            if line.startswith("cpu"):
                name,*values=line.split()
                ticks=list(map(int, values[:8]))
                snapshot[name]=(sum(ticks),ticks[3]+ticks[4])
    return snapshot


def usage(a,b):
    return {key:round(100*(1-(idle-a[key][1])/(total-a[key][0])),2)
            for key,(total,idle) in b.items() if key in a and total>a[key][0]}


@contextmanager
def monitor(log):
    with tempfile.TemporaryFile() as report:
        cmd=[decoder(),"-nostdin","-hide_banner","-nostats","-xerror","-f","mp3",
             "-i","pipe:0","-af","silencedetect=noise=-50dB:d=2","-f","null","-"]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=report) as proc:
            try:
                yield proc.stdin
                proc.stdin.close()
                if proc.wait(timeout=15):
                    raise ValueError("MP3 decoder failed")
            finally:
                if proc.poll() is None:
                    proc.kill()
        report.seek(0)
        gaps=0
        for line in report:
            if b"silence_start:" in line:
                gaps+=1
                log(silence_start_seconds=float(line.split(b"silence_start:")[1].split()[0]))
        if gaps:
            raise ValueError("Silence detected, review programme")


def listener(until,stop,log=None):
    audio=bytearray()
    gaps=total=0
    longest=0
    sampling=monitor(log) if log else nullcontext()
    with sampling as sink, build_opener(ProxyHandler({})).open("http://127.0.0.1:18082/musicx.mp3",timeout=10) as stream:
        previous=time.monotonic()
        while previous<until and not stop.is_set():
            data=stream.read(4096)
            if not data:
                raise ValueError("unexpected EOF")
            now=time.monotonic()
            longest=max(longest,now-previous)
            gaps+=int(now-previous>2)
            previous=now
            if sink:
                sink.write(data)
            total+=len(data)
            if len(audio)<192000:
                audio.extend(data)
    return total,gaps,round(longest,3),audio


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--clients",type=int,choices=[1,10,50,100],default=1)
    parser.add_argument("--seconds",type=int,default=60)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if not 10<=args.seconds<=259200 or not decoder():
        parser.error("10..259200 seconds and FFmpeg required")
    with args.output.open("x",encoding="utf8") as out:
        guard=threading.Lock()
        def log(**fields):
            with guard:
                print(json.dumps(dict(time=int(time.time()),**fields)),file=out,flush=True)
        first=cpu()
        start=time.monotonic()
        end=start+args.seconds
        loads=[]
        with ThreadPoolExecutor(args.clients) as pool:
            stop=threading.Event()
            jobs=[pool.submit(listener,end,stop,log if i==0 else None) for i in range(args.clients)]
            previous=None
            while time.monotonic()<end:
                time.sleep(min(10,max(0,end-time.monotonic())))
                last=cpu()
                now=usage(first,last)
                first=last
                if "cpu" in now:
                    loads.append(now["cpu"])
                disk=shutil.disk_usage(".")
                mem=Path("/proc/meminfo")
                available=next((int(x.split()[1]) for x in mem.read_text().splitlines()
                                if x.startswith("MemAvailable:")),None) if mem.exists() else None
                try:
                    with build_opener(ProxyHandler({})).open("http://127.0.0.1:18082/now",timeout=2) as reply:
                        meta=json.loads(reply.read(65536))
                    song=(meta.get("artist"),meta.get("title"))
                    log(live=bool(meta.get("live")),has_title=bool(song[1]),changed=song!=previous)
                    previous=song
                except (OSError,ValueError,AttributeError):
                    log(metadata_error=True)
                log(cpu=now,free_percent=round(100*disk.free/disk.total,2),available_kib=available)
                if any(j.done() and j.exception() for j in jobs):
                    # Other listeners have a common deadline. Stop the experiment on first failure.
                    stop.set()
                    log(failed=True)
                    break
        results=[j.result() for j in jobs]
        for _,_,_,audio in results:
            subprocess.run([decoder(),"-nostdin","-v","error","-f","mp3","-i","pipe:0",
                            "-f","null","-"],input=audio,timeout=20,check=True)
        size=sum(r[0] for r in results)
        gaps=sum(r[1] for r in results)
        rate=size*8/args.seconds/1000
        log(clients=args.clients,seconds=args.seconds,bytes=size,gaps=gaps,
            longest_gap=max(r[2] for r in results),aggregate_kbit_s=round(rate,1),
            projected_tb_30_days=round(rate*1000*2592000/8/1e12,4),
            cpu_p95=sorted(loads)[math.ceil(.95*len(loads))-1] if loads else None)
        if gaps or rate<args.clients*192*.9:
            raise SystemExit("Insufficient delivery")


if __name__=="__main__":
    main()
