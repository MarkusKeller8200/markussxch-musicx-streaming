"""Disposable Linux test using only tracked files, random keys and synthetic music."""
import json
from http.client import HTTPException
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import build_opener, ProxyHandler


def check(root):
    project = "mxtci"+secrets.token_hex(8)
    env = ".env.standalone"
    subprocess.run([sys.executable,"publish_plan.py","--keys",env],cwd=root,check=True)

    def compose(*args, data=None, capture=False):
        return subprocess.run(["docker","compose","-p",project,"--env-file",env,
                               "-f","compose.standalone.yaml",*args],cwd=root,input=data,
                              stdout=subprocess.PIPE if capture else None,check=True,timeout=480).stdout

    def get(port,path):
        return build_opener(ProxyHandler({})).open(f"http://127.0.0.1:{port}{path}",timeout=7)

    def status():
        deadline=time.monotonic()+20
        while True:
            try:
                with get(18081,"/api/status") as reply:
                    return json.load(reply)
            except (OSError,HTTPException):
                if time.monotonic()>=deadline:
                    raise
                time.sleep(.25)

    try:
        (root/"music").mkdir()
        (root/"emergency").mkdir()
        compose("up","-d","--build","--wait","core","icecast")
        for hz,name in [(330,"emergency/backup"),(440,"music/a"),(660,"music/b")]:
            audio=compose("exec","-T","core","ffmpeg","-v","error","-f","lavfi","-i",
                          f"sine=frequency={hz}:duration={4 if hz==330 else 32}",
                          "-metadata",f"title=Tone{hz}","-f","mp3","pipe:1",capture=True)
            (root/(name+".mp3")).write_bytes(audio)
        compose("up","-d","--build")
        compose("run","--rm","--build","import")
        for _ in range(60):
            time.sleep(2)
            s=status()
            if s.get("title") in ("Tone440","Tone660") and s.get("live"):
                break
        else:
            raise RuntimeError("No approved track on the primary mount")
        with get(18081,"/") as r:
            assert b"GNU GENERAL PUBLIC LICENSE" in r.read()
        with get(18082,"/embed") as r:
            assert r.status == 200
        with get(18082,"/musicx.mp3") as listener:
            compose("stop","-t","2","core","web")
            start=time.monotonic()
            previous=start
            audio=bytearray()
            titles=set()
            while time.monotonic()-start<37:
                chunk=listener.read(4096)
                if not chunk or time.monotonic()-previous>2:
                    raise RuntimeError("Audio gap during controller outage")
                audio.extend(chunk)
                previous=time.monotonic()
                if len(audio)%49152==0:
                    with get(18082,"/now") as r:
                        titles.add(json.load(r)["title"])
            assert {"Tone440","Tone660"}<=titles, "No metadata change"
            assert len(audio)>800000
            pcm=compose("exec","-T","player","ffmpeg","-v","error","-f","mp3","-i","pipe:0",
                        "-ac","1","-ar","8000","-f","s16le","pipe:1",data=audio,capture=True)
            assert len(pcm)>530000 and all(any(pcm[i:i+16000]) for i in range(0,len(pcm)-15999,16000))
            compose("start","core","web")
            resumed=status()
            assert resumed["live"] and listener.read(4096)
        before=resumed["services"]["next_at"]
        compose("restart","-t","2","sender")
        for _ in range(35):
            time.sleep(2)
            s=status()
            if s.get("title") in ("Tone440","Tone660") and s["services"]["next_at"]>before:
                print("Standalone listener, outage and restart OK")
                return
        raise RuntimeError("Sender failed to recover")
    except Exception:
        compose("ps","-a")
        compose("logs","--tail","12","web","sender","liquidsoap","player")
        raise
    finally:
        compose("down","-v","--remove-orphans","-t","2")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        for path in subprocess.check_output(["git","ls-files","-z"]).decode().split("\0"):
            if path and Path(path).is_file() and not Path(path).is_symlink():
                (root/path).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,root/path)
        check(root)
