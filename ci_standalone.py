"""Disposable Linux test using only tracked files, random keys and synthetic music."""
import json
import array
from contextlib import ExitStack
from urllib.error import HTTPError
from http.client import HTTPException
from pathlib import Path
import secrets
import shutil
import subprocess
import os
import tempfile
import time
from urllib.request import build_opener, ProxyHandler


def check_capacity(get, status):
    """Fixed loopback player on the disposable 104-slot synthetic stack only."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from pilot_measure import cpu, usage

    stop = Event()

    def read_audio(stream):
        previous = time.monotonic()
        total = 0
        gap = 0
        while not stop.is_set():
            chunk = stream.read(4096)
            now = time.monotonic()
            gap = max(gap, now-previous)
            if not chunk or gap > 2:
                stop.set()
                raise RuntimeError("Listener disconnected or stalled")
            total += len(chunk)
            previous = now
        return total, gap

    with ExitStack() as stack, ThreadPoolExecutor(max_workers=100) as pool:
        jobs = []
        try:
            for target in (1, 10, 50, 100):
                baseline = cpu()
                while len(jobs) < target:
                    if stop.is_set():
                        raise RuntimeError("Audio interrupted during ramp")
                    stream = stack.enter_context(get(18082, "/musicx.mp3"))
                    if len(stream.read(4096)) != 4096:
                        raise RuntimeError("Missing audio")
                    jobs.append(pool.submit(read_audio, stream))
                if stop.wait(5):
                    raise RuntimeError("Audio interruption at target load")
                with get(18081, "/musicx.mp3") as monitor:
                    assert len(monitor.read(4096)) == 4096
                service = status()
                assert service["live"] and not service.get("fallback")
                memory = {line.split(":")[0]:int(line.split()[1])
                          for line in Path("/proc/meminfo").read_text().splitlines()
                          if line.startswith(("MemAvailable:", "MemTotal:"))}
                free = 100*memory["MemAvailable"]/memory["MemTotal"]
                load = usage(baseline, cpu())["cpu"]
                print(f"Listeners={target} cpu={load}% available={free:.1f}% "
                      f"reserve_ms={service['services']['reserve_ms']}", flush=True)
                if free < 20 or load > 80:
                    raise RuntimeError("Insufficient runner headroom")
            try:
                with get(18082, "/musicx.mp3"):
                    raise AssertionError("Player exceeded 100 listener slots")
            except HTTPError as error:
                with error:
                    assert error.code == 503 and error.headers.get("Retry-After") == "10"
            if stop.wait(2):
                raise RuntimeError("Existing streams interrupted at capacity")
        finally:
            stop.set()
        results = [job.result() for job in jobs]
        assert all(size >= 8192 for size, _ in results)
        print(f"Received bytes={sum(n for n, _ in results)} "
              f"max_gap_s={max(g for _, g in results):.3f}", flush=True)
    # A closed socket is noticed on the next write, not when the client exits.
    deadline = time.monotonic() + 5
    while True:
        try:
            with get(18082, "/musicx.mp3") as fresh:
                assert len(fresh.read(4096)) == 4096
                assert time.monotonic() <= deadline, "Listener slot released too late"
                break
        except HTTPError as error:
            with error:
                if error.code != 503 or time.monotonic() >= deadline:
                    raise
            time.sleep(.2)
    print("100 listeners, controlled rejection, monitor and reconnect OK", flush=True)


def check(root):
    project = "mxtci"+secrets.token_hex(8)
    env = ".env.standalone"
    def nas(action):
        subprocess.run(["sh","ds918.sh",action],cwd=root,check=True,timeout=480,
                       env=dict(os.environ,MXT_DS_PROJECT=project))

    nas("init")
    original = (root/env).read_bytes()
    nas("init")
    if original != (root/env).read_bytes():
        raise AssertionError("Reinitialisation changed keys")
    config = original.decode().replace("MXT_CLIENTS=12","MXT_CLIENTS=104").replace("MXT_BITRATE=192","MXT_BITRATE=256")
    (root/env).write_text(config)
    print("DS918 init and key preservation OK", flush=True)

    def compose(*args, data=None, capture=False, stream=False):
        cmd = ["docker","compose","-p",project,"--env-file",env,"-f","compose.standalone.yaml",*args]
        if stream:
            return subprocess.Popen(cmd,cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        return subprocess.run(cmd,cwd=root,input=data,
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
        compose("up","-d","--build","--wait","core","icecast")
        # The runner may have no FFmpeg. Use the isolated image with the real decoder.
        for filename in ("test_sender_rejoin.py", "test_signal_watch.py", "test_signal_alarm.py", "test_live_input.py", "test_inserts.py"):
            suite = (root/"tests"/filename).read_bytes()
            compose("exec", "-T", "core", "python3", "-",
                    data=suite+b"\nfrom radio_files import decoder\nassert decoder()\nunittest.main(verbosity=2)\n")
        for hz,name in [(330,"emergency/backup"),(440,"music/a"),(660,"music/b")]:
            audio=compose("exec","-T","core","ffmpeg","-v","error","-f","lavfi","-i",
                          f"sine=frequency={hz}:duration={4 if hz==330 else 32}",
                          "-metadata",f"title=Tone{hz}","-f","mp3","pipe:1",capture=True)
            (root/(name+".mp3")).write_bytes(audio)
        nas("build")
        nas("start")
        import offline_images
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)/"package"
            checksum = offline_images.export(package, project)
            if offline_images.install(package, checksum) != project:
                raise AssertionError("Unexpected project after offline transfer")
            compose("run", "--rm", "--no-deps", "--pull", "never", "import",
                    "python3", "build_info.py", "--check")
            print("Standalone image save, load and offline importer OK", flush=True)
        # The sensitive services must have no IPv4 default route.
        isolated = ("from pathlib import Path\n"
                    "assert not any(row.split()[1]=='00000000' for row in "
                    "Path('/proc/net/route').read_text().splitlines()[1:] if row.strip())")
        for service in ("core","sender"):
            compose("exec","-T",service,"python3","-c",isolated)
        compose("run","--rm","--no-deps","import","python3","-c",isolated)
        nas("import")
        for _ in range(60):
            time.sleep(2)
            s=status()
            if s.get("title") in ("Tone440","Tone660") and s.get("live"):
                break
        else:
            raise RuntimeError("No approved track on the primary mount")
        revision = s["services"]["revision"]
        assert revision and not s.get("fallback")
        check_capacity(get, status)
        with get(18081,"/") as r:
            page=r.read()
            assert b"GNU GENERAL PUBLIC LICENSE" in page and b"Sendemonitor" in page
            assert b"#studio" not in page and s["services"]["reserve_ms"]>=48*3600000
        for path in ("/standalone.js","/standalone.css"):
            with get(18081,path) as r:
                assert r.status==200 and r.read()
        for path in ("/", "/embed"):
            with get(18082, path) as public:
                assert b'href="/info"' in public.read()
        with get(18082, "/info") as public:
            content = public.read()
            assert b"Radio h" in content and b"Angabe offen" in content and b"Start-MusiCX" not in content
        print("Local player and embed information OK")
        with get(18082,"/musicx.mp3") as probe:
            sender_id=compose("ps","-q","sender",capture=True)
            assert probe.read(4096)
            compose("up","-d","--no-deps","--force-recreate","--no-build","web")
            assert status()["live"] and probe.read(4096)
            assert sender_id and sender_id==compose("ps","-q","sender",capture=True)
        compose("exec","-T","player","python3","pilot_measure.py","--seconds","12",
                "--output","/tmp/stream.jsonl")
        print("Isolated worker, web replacement, reserve and short MP3 probe OK")
        with get(18082,"/embed") as r:
            assert r.status == 200
        import ci_core_link
        initial = status()["services"]
        assert initial["reserve_ms"] >= 48*3600000
        ci_core_link.trial(project, compose, get)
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
            def check_rate(data):
                rate = compose("exec","-T","player","ffprobe","-v","error","-f","mp3",
                               "-select_streams","a:0","-show_entries","stream=bit_rate",
                               "-of","csv=p=0","pipe:0",data=data,capture=True)
                assert rate.strip()==b"256000", rate
            check_rate(audio)
            pcm=compose("exec","-T","player","ffmpeg","-v","error","-f","mp3","-i","pipe:0",
                        "-ac","1","-ar","8000","-f","s16le","pipe:1",data=audio,capture=True)
            assert len(pcm)>530000 and all(any(pcm[i:i+16000]) for i in range(0,len(pcm)-15999,16000))
            compose("start","core","web")
            resumed=status()
            assert resumed["live"] and listener.read(4096)
            services = resumed["services"]
            assert services["revision"] == initial["revision"]
            assert 0 < services["reserve_ms"] <= initial["reserve_ms"]
            print("Independent playout during management outage, remaining ms:",
                  services["reserve_ms"], flush=True)
        before=resumed["services"]["next_at"]
        with get(18082,"/musicx.mp3") as reserve:
            assert reserve.read(4096)
            compose("stop","-t","2","sender")
            backup=reserve.read(6*32000)
        check_rate(backup[-64000:])
        decoded=compose("exec","-T","player","ffmpeg","-v","error","-f","mp3","-i","pipe:0",
                        "-ac","1","-ar","8000","-f","s16le","pipe:1",data=backup,capture=True)
        samples=array.array("h",decoded)[-16000:]
        crossings=sum(a<=0<b for a,b in zip(samples,samples[1:]))
        assert len(samples)==16000 and abs(crossings-660)<18 and max(samples)-min(samples)>500, crossings
        fallback=status()
        print("Reserve status",fallback.get("server_name"),fallback.get("fallback"),fallback.get("live"))
        assert fallback.get("fallback") and fallback.get("live"), "Reserve missing from monitor"
        print("Liquidsoap backup audio OK")
        import ci_standby
        ci_standby.trial(compose, get, status, root, before)
        print("Standalone listener, outage and restart OK")
        recovered = status()["services"]
        assert recovered["revision"] == revision and recovered["next_at"] > before
        print("Cold start and restart with retained plan revision OK", flush=True)
        import ci_portal
        ci_portal.check(compose,root/env)
    except Exception:
        compose("ps","-a")
        compose("logs","--tail","12","web","sender","liquidsoap","player")
        raise
    finally:
        if "MXT_TLS_DIR=" in (root/env).read_text():
            compose("-f","compose.portal.yaml","down","-v","--remove-orphans","-t","2")
        else:
            compose("down","-v","--remove-orphans","-t","2")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        for path in subprocess.check_output(["git","ls-files","-z"]).decode().split("\0"):
            if path and Path(path).is_file() and not Path(path).is_symlink():
                (root/path).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,root/path)
        check(root)
