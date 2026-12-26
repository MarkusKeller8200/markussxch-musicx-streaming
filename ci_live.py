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
        if max(part)-min(part)>500 and any(abs(hz-f)<12 for f in targets[len(matched)]):
            matched.append(hz)
            if len(matched)==len(targets):
                return matched
    raise AssertionError(f"Missing DJ or Auto-DJ audio after {matched}")


def submit(method, secret, data):
    key = base64.b64encode(("source:"+secret).encode()).decode()
    extra = "Transfer-Encoding: chunked\r\n" if method=="PUT" else ""
    with socket.create_connection(("127.0.0.1",18091),timeout=6) as sock:
        sock.sendall((f"{method} /studio.mp3 HTTP/1.0\r\nAuthorization: Basic {key}\r\n"
                      f"{extra}Content-Type: audio/mpeg\r\n\r\n").encode())
        with sock.makefile("rb") as reply:
            assert b" 200 " in reply.readline(256), "DJ input unavailable"
            for pos in range(0,len(data),2400):
                packet = data[pos:pos+2400]
                if method=="PUT":
                    packet = ("%x\r\n"%len(packet)).encode()+packet+b"\r\n"
                sock.sendall(packet)
                time.sleep(.1)
            if method=="PUT":
                sock.sendall(b"0\r\n\r\n")
            sock.shutdown(socket.SHUT_WR)
            reply.read(2048)


def trial(studio, get, secret, before):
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
    from relay_sequence import BLOCK, RATE, transition
    def raw_tone(hz):
        return studio("exec","-T","player","ffmpeg","-v","error","-f","lavfi","-i",
                      f"sine=frequency={hz}:duration=3","-ar","44100","-ac","2",
                      "-f","s16le","pipe:1",capture=True)
    def interrupted():
        news = raw_tone(1250)
        for offset in range(0,len(news),BLOCK):
            yield news[offset:offset+BLOCK]
        raise TimeoutError
    reports = []
    pcm = b"".join(transition(raw_tone(820),interrupted(),raw_tone(1540),6*RATE,report=reports.append))
    assert reports==["interrupted"]
    first = tone(970)
    second = studio("exec","-T","player","ffmpeg","-v","error","-f","s16le","-ar","44100",
                    "-ac","2","-i","pipe:0","-b:a","192k","-f","mp3","pipe:1",data=pcm,capture=True)
    with get("/musicx.mp3",18084) as listener:
        assert listener.status==200
        audio = bytearray(listener.read(48000))
        def inject():
            submit("SOURCE",secret,first)
            time.sleep(6)
            submit("PUT",secret,second)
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
