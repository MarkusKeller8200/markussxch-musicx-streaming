"""Bounded listener test against an isolated local Docker pilot only."""
import argparse
from http.client import HTTPException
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
from station_node import NoRedirect


def local(path, timeout):
    return build_opener(ProxyHandler({}),NoRedirect()).open("http://127.0.0.1:"+path,timeout=timeout)


def counters(root=Path("/proc")):
    # Aggregate only. No IPs, mount paths, volume names or user identities.
    try:
        io = dict(row.split()[:2] for row in (root/"vmstat").read_text().splitlines())
        net = [row.split(":",1)[1].split() for row in (root/"net/dev").read_text().splitlines()
               if ":" in row and row.split(":")[0].strip()!="lo"]
        result = dict(read_kib=int(io["pgpgin"]),write_kib=int(io["pgpgout"]),
                    rx_bytes=sum(int(n[0]) for n in net),tx_bytes=sum(int(n[8]) for n in net))
        if "oom_kill" in io:
            result["oom_kill"] = int(io["oom_kill"])
        return result
    except (OSError,KeyError,IndexError,ValueError):
        return {}


def summary(results, seconds, loads):
    sizes = [r[0] for r in results]
    rates = [n*8/seconds/1000 for n in sizes]
    rate = sum(rates)
    gaps = sum(r[1] for r in results)
    return dict(clients=len(results),seconds=seconds,bytes=sum(sizes),gaps=gaps,
                longest_gap=max(r[2] for r in results),aggregate_kbit_s=round(rate,1),
                slowest_kbit_s=round(min(rates),1),audio_ok=not gaps and min(rates)>=192*.9,
                projected_tb_30_days=round(rate*1000*2592000/8/1e12,4),
                cpu_p95=sorted(loads)[math.ceil(.95*len(loads))-1] if loads else None)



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
    with sampling as sink, local("18082/musicx.mp3",10) as stream:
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
    parser.add_argument("--standalone",action="store_true",help="Require an active Standalone plan")
    args=parser.parse_args()
    if not 10<=args.seconds<=259200 or not decoder():
        parser.error("10..259200 seconds and FFmpeg required")
    with args.output.open("x",encoding="utf8") as out:
        guard=threading.Lock()
        def log(**fields):
            with guard:
                print(json.dumps(dict(time=int(time.time()),**fields)),file=out,flush=True)
        def station():
            with local("18081/api/status",3) as reply:
                status=json.loads(reply.read(262144))
            service=status.get("services") or {}
            if (not status.get("live") or status.get("fallback") or service.get("mode")=="fallback"
                or not service.get("sender") or service.get("next_at",0)+15000<time.time()*1000):
                raise ValueError("no current Standalone programme")
            last=service.get("last_mix") or {}
            log(reserve_ms=service["reserve_ms"],sender_free=service["free_percent"],
                mix_ms=last.get("mix_ms"),mix_at=last.get("at_ms"))
        log(start=True,clients=args.clients,seconds=args.seconds,standalone=args.standalone)
        if args.standalone:
            station()
        first=cpu()
        baseline=counters()
        start=time.monotonic()
        end=start+args.seconds
        loads=[]
        with ThreadPoolExecutor(args.clients) as pool:
            stop=threading.Event()
            jobs=[pool.submit(listener,end,stop,log if i==0 else None) for i in range(args.clients)]
            previous=None
            try:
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
                        with local("18082/now",2) as reply:
                            meta=json.loads(reply.read(65536))
                        song=(meta.get("artist"),meta.get("title"))
                        log(live=bool(meta.get("live")),has_title=bool(song[1]),changed=song!=previous)
                        previous=song
                    except (OSError,ValueError,AttributeError,HTTPException):
                        log(metadata_error=True)
                    if args.standalone:
                        try:
                            station()
                        except (OSError,ValueError,AttributeError,TypeError,KeyError,HTTPException):
                            log(station_missing=True)
                    current=counters()
                    delta={k:v-baseline[k] for k,v in current.items() if k in baseline and v>=baseline[k]}
                    baseline=current
                    log(io=delta,cpu=now,free_percent=round(100*disk.free/disk.total,2),available_kib=available)
                    if any(j.done() and j.exception() for j in jobs):
                        # Other listeners have a common deadline. Stop the experiment on first failure.
                        stop.set()
                        log(failed=True)
                        break
            finally:
                if time.monotonic()<end:
                    stop.set()
        results=[j.result() for j in jobs]
        for _,_,_,audio in results:
            subprocess.run([decoder(),"-nostdin","-v","error","-f","mp3","-i","pipe:0",
                            "-f","null","-"],input=audio,timeout=20,check=True)
        report=summary(results,args.seconds,loads)
        log(completed=True,**report)
        if not report["audio_ok"]:
            raise SystemExit("Insufficient delivery")


if __name__=="__main__":
    main()
