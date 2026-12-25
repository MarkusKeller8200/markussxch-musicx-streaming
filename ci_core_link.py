"""Disconnect only the disposable Compose test controller, leaving its process alive."""
import array
import json
import re
import subprocess
import time


def check_audio(pcm):
    samples = array.array("h", pcm)
    tones = set()
    for offset in range(0, len(samples)-7999, 8000):
        block = samples[offset:offset+8000]
        if max(block)-min(block)<500:
            raise RuntimeError("Silent interval during Core isolation")
        hz = sum(a <= 0 < b for a,b in zip(block,block[1:]))
        tones.update(t for t in (440,660) if abs(hz-t)<10)
    if len(samples)<35*8000 or tones!={440,660}:
        raise RuntimeError("Two programme tones required during Core isolation")


def trial(project, compose, get):
    if not re.fullmatch(r"mxtci[0-9a-f]{16}", project):
        raise ValueError("Disposable project required")

    def docker(*args):
        return subprocess.check_output(["docker",*args],timeout=15).decode().strip()

    def identity(service):
        cid = compose("ps","--status","running","-q",service,capture=True).decode().strip()
        if not re.fullmatch("[0-9a-f]{12,64}",cid):
            raise RuntimeError("Expected one test container")
        label = '{{index .Config.Labels "com.docker.compose.project"}}'
        if docker("inspect","--format",label,cid)!=project:
            raise RuntimeError("Wrong test project")
        return cid, docker("inspect","--format","{{.State.StartedAt}}",cid)

    def pending():
        code = "from pathlib import Path; print(len(list(Path('/data/events').glob('*.json'))))"
        return int(compose("exec","-T","sender","python3","-c",code,capture=True))

    def linked():
        compose("exec","-T","sender","python3","-c",
                "from station_node import request; request('GET','/v1/status')")

    controller = identity("core")
    sender = identity("sender")
    network = project+"_radio"
    if docker("network","inspect","--format","{{.Internal}}",network)!="true":
        raise RuntimeError("Expected internal network")
    linked()
    core = controller[0]
    docker("network","disconnect",network,core)
    try:
        if docker("inspect","--format","{{len .NetworkSettings.Networks}}",core)!="0":
            raise RuntimeError("Core is still attached")
        with get(18082,"/musicx.mp3") as listener:
            start = last = time.monotonic()
            audio = bytearray()
            titles = set()
            gap = 0
            while last-start < 41:
                chunk = listener.read(4096)
                now = time.monotonic()
                gap = max(gap,now-last)
                if not chunk or gap>2:
                    raise RuntimeError("Listener lost during network separation")
                last = now
                audio.extend(chunk)
                if len(audio)%49152==0:
                    with get(18082,"/now") as response:
                        titles.add(json.load(response)["title"])
        if not {"Tone440","Tone660"}<=titles:
            raise RuntimeError("Missing title change")
        queued = pending()
        if not queued or identity("core")!=controller or identity("sender")!=sender:
            raise RuntimeError("Missing journal or unexpected restart")
    finally:
        docker("network","connect","--alias","core",network,core)
    linked()
    pcm = compose("exec","-T","player","ffmpeg","-v","error","-f","mp3","-i","pipe:0",
                  "-ac","1","-ar","8000","-f","s16le","pipe:1",data=audio,capture=True)
    check_audio(pcm)
    until = time.monotonic()+40
    while pending():
        if time.monotonic()>=until:
            raise RuntimeError("Events not acknowledged after Core reconnection")
        time.sleep(1)
    if identity("core")!=controller or identity("sender")!=sender:
        raise RuntimeError("Unexpected restart after reconnection")
    print(f"Core network isolated: both tones, {queued} queued then drained, max gap {gap:.3f} s")
