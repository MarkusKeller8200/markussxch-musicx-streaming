"""Disposable CI only. Check one DJ session on one uninterrupted HTTPS connection."""
import array
from concurrent.futures import ThreadPoolExecutor
import json
import re
import time
from urllib.parse import urlencode

from ci_live import submit
from ci_relay import write_clip
from portal_accounts import totp


def verify(samples):
    stages = [(440,660),(820,),(1250,),(1540,),(440,660)]
    measured = []
    for pos in range(0,len(samples)-7999,2000):
        part = samples[pos:pos+8000]
        hz = sum(a<=0<b for a,b in zip(part,part[1:]))
        if max(part)-min(part)>500 and any(abs(hz-target)<14 for target in stages[len(measured)]):
            measured.append(hz)
            if len(measured)==len(stages):
                return measured
    raise AssertionError(f"Incomplete session, measured Hz {measured}")


def trial(secure,get,env_file,root,secret,operator,password,otp_key):
    control = root/"commands"
    control.mkdir()
    # Private parent (0700). Permit creation of disposable commands by the container UID.
    control.chmod(0o703)
    clips = root/"announcements"
    clips.mkdir()
    with env_file.open("a") as out:
        print("MXT_RELAY_OUT="+str(control),file=out)
        print("MXT_SESSION_DIR="+str(clips),file=out)
    def run(*args,**kwargs):
        return secure("-f","compose.live.yaml","-f","compose.relay-plan.yaml",
                      "-f","compose.relay-admin.yaml","-f","compose.adhoc.yaml",*args,**kwargs)
    def generate(hz,length,fmt):
        return run("exec","-T","player","ffmpeg","-v","error","-f","lavfi","-i",
                   f"sine=frequency={hz}:duration={length}","-ar","44100","-ac","2",
                   "-b:a","192k","-f",fmt,"pipe:1",capture=True)
    for name,hz in (("intro",820),("outro",1540)):
        write_clip(clips/(name+".wav"),generate(hz,3,"s16le"))
    live = generate(1250,10,"mp3")
    before = int(time.time()*1000)
    run("up","-d","--no-build","--no-deps","--force-recreate","web","sender","dj-bridge")
    for _ in range(45):
        try:
            with get("/login") as login:
                if login.status==200:
                    break
        except OSError:
            pass
        time.sleep(1)
    else:
        raise RuntimeError("Session portal unavailable")
    form = dict(email=operator,password=password,code=totp(otp_key,int(time.time())//30))
    with get("/login",body=urlencode(form)) as login:
        assert login.status==303
        cookie = login.getheader("Set-Cookie").split(";")[0]
    for _ in range(45):
        page = get("/adhoc",cookie=cookie).read()
        if b"<strong>Bereit</strong>" in page:
            break
        time.sleep(1)
    else:
        raise RuntimeError("DJ session feed not ready")
    # The recreated sender stays silent until its next planned boundary.
    # Without it nothing consumes the DJ input, and the upload is dropped after two seconds.
    for _ in range(45):
        current = run("exec","-T","sender","python3","-c",
            "import json; print(json.load(open('/data/status.json'))['started_ms'])",capture=True)
        if int(current)>before:
            break
        time.sleep(1)
    else:
        raise RuntimeError("primary sender did not restart")
    marker = re.search(rb'name="session" value="([0-9a-f]+)"',page)[1].decode()
    start = dict(session=marker,version="none",action="start",source="dj",
                 minutes="15",bank="default",duck="24")
    time.sleep(10)
    with get("/musicx.mp3",18084) as listener:
        assert listener.status==200
        audio = bytearray(listener.read(48000))
        def inject():
            time.sleep(3)
            with get("/adhoc",body=urlencode(start),cookie=cookie) as reply:
                assert reply.status==303, reply.status
            for _ in range(20):
                if b"Warte auf Ton" in get("/adhoc",cookie=cookie).read():
                    break
                time.sleep(.25)
            else:
                raise RuntimeError("DJ input not armed")
            submit("PUT",secret,live)
        with ThreadPoolExecutor(max_workers=1) as pool:
            sending = pool.submit(inject)
            deadline = time.monotonic()+55
            end = None
            while time.monotonic()<deadline:
                block = listener.read(4096)
                assert block, "HTTPS listener disconnected"
                audio.extend(block)
                if sending.done():
                    sending.result()
                    end = end or time.monotonic()+18
                    if time.monotonic()>=end:
                        break
            else:
                raise TimeoutError("Session timeout")
    raw = run("exec","-T","player","ffmpeg","-v","error","-f","mp3","-i","pipe:0",
              "-ac","1","-ar","8000","-f","s16le","pipe:1",data=audio,capture=True)
    print("DJ session on one HTTPS listener, measured Hz:",verify(array.array("h",raw)),flush=True)
    assert get("/logout",body="",cookie=cookie).status==303
