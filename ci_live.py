"""Exercise both DJ upload protocols through one real HTTPS listener in disposable CI."""
import array
import base64
from concurrent.futures import ThreadPoolExecutor
import socket
import time


def verify(samples, relay=False):
    auto = (440,660)
    targets = (auto,(970,),auto,(1250,),auto)
    if relay:
        targets = (auto,(970,),auto,(820,),(1250,),(1540,),auto)
    matched = []
    # Require a continuous second per stage. Ignore mixed boundaries.
    for offset in range(0,len(samples)-7999,2000):
        part = samples[offset:offset+8000]
        hz = sum(a<=0<b for a,b in zip(part,part[1:]))
        if relay and len(matched)==4 and abs(hz-530)<12 and max(part)-min(part)>500:
            raise AssertionError("Stale audio from the announcement reached the listener")
        if max(part)-min(part)>500 and any(abs(hz-f)<12 for f in targets[len(matched)]):
            matched.append(hz)
            if len(matched)==len(targets):
                return matched
    raise AssertionError(f"Missing DJ or Auto-DJ audio after {matched}")


def submit(method, secret, data, *, on_busy=None, connected=None):
    key = base64.b64encode(("source:"+secret).encode()).decode()
    extra = "Transfer-Encoding: chunked\r\n" if method=="PUT" else ""
    with socket.create_connection(("127.0.0.1",18091),timeout=6) as sock:
        sock.sendall((f"{method} /studio.mp3 HTTP/1.0\r\nAuthorization: Basic {key}\r\n"
                      f"{extra}Content-Type: audio/mpeg\r\n\r\n").encode())
        with sock.makefile("rb") as reply:
            status = reply.readline(256)
            if b" 409 " in status and on_busy:
                on_busy()
                return
            assert b" 200 " in status, "DJ input unavailable"
            if connected:
                connected()
            live = not isinstance(data,bytes)
            chunks = data if live else (data[i:i+2400] for i in range(0,len(data),2400))
            for packet in chunks:
                if method=="PUT":
                    packet = ("%x\r\n"%len(packet)).encode()+packet+b"\r\n"
                sock.sendall(packet)
                if not live:
                    time.sleep(.1)
            if method=="PUT":
                sock.sendall(b"0\r\n\r\n")
            sock.shutdown(socket.SHUT_WR)
            reply.read(2048)


def trial(studio, get, secret, before, folder, context, snapshot, publish_trial):
    # Do not open the listener while Liquidsoap is covering a sender restart.
    for _ in range(45):
        current = studio("exec","-T","sender","python3","-c",
            "import json; print(json.load(open('/data/status.json'))['started_ms'])",capture=True)
        if int(current)>before:
            break
        time.sleep(2)
    else:
        raise RuntimeError("primary sender did not restart")
    time.sleep(6)
    def tone(hz):
        return studio("exec","-T","player","ffmpeg","-v","error","-f","lavfi","-i",
                      f"sine=frequency={hz}:duration=4","-ar","44100","-ac","2",
                      "-b:a","192k","-f","mp3","pipe:1",capture=True)
    from ci_relay import packets, verify_busy
    def raw_tone(hz):
        return studio("exec","-T","player","ffmpeg","-v","error","-f","lavfi","-i",
                      f"sine=frequency={hz}:duration=3","-ar","44100","-ac","2",
                      "-f","s16le","pipe:1",capture=True)
    first = tone(970)
    from ci_relay import write_clip
    relay = folder.parent/"relay"
    (relay/"clips").mkdir()
    write_clip(relay/"clips"/("a"*24+".wav"),raw_tone(820))
    write_clip(relay/"clips"/("b"*24+".wav"),raw_tone(1540))
    news = raw_tone(530)+raw_tone(1250)
    target = publish_trial()
    time.sleep(max(0,target-time.time()-23))
    with get("/musicx.mp3",18084) as listener:
        assert listener.status==200
        audio = bytearray(listener.read(48000))
        def inject():
            def competing():
                def denied():
                    verify_busy(folder,snapshot)
                def unexpected():
                    raise AssertionError("relay displaced DJ")
                submit("PUT",secret,b"",on_busy=denied,connected=unexpected)
            submit("SOURCE",secret,first,connected=competing)
            time.sleep(6)
            from relay_dispatch import wait_for_plan
            selection = wait_for_plan(relay/"schedule.json",folder.parent/"relay-log.sqlite3",timeout=30)
            assert selection and selection[2]==target-3
            from contextlib import closing
            time.sleep(max(0,selection[2]-time.time()-1))
            with closing(packets(studio,folder,context,selection,news)) as stream:
                submit("PUT",secret,stream)
        with ThreadPoolExecutor(max_workers=1) as pool:
            sending = pool.submit(inject)
            deadline = time.monotonic()+50
            end = None
            while time.monotonic()<deadline:
                chunk = listener.read(4096)
                assert chunk, "listener disconnected"
                audio.extend(chunk)
                if sending.done():
                    sending.result()
                    end = end or time.monotonic()+12
                    if time.monotonic()>=end:
                        break
            else:
                raise TimeoutError("DJ trial timed out")
    raw = studio("exec","-T","player","ffmpeg","-v","error","-f","mp3","-i","pipe:0",
                 "-ac","1","-ar","8000","-f","s16le","pipe:1",data=audio,capture=True)
    print("Single HTTPS listener, SOURCE and PUT, measured Hz:",verify(array.array("h",raw),relay=True),flush=True)
