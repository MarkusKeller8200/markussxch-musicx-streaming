"""Optional Icecast-compatible MP3 input for the local standalone sender."""
import base64
from portal_accounts import derive
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import re
import struct
import subprocess
import threading
import time

from radio_files import atomic, decoder


# 100 ms, stereo signed 16-bit little endian at 44.1 kHz.
BLOCK = 17640


class Feed:
    gap_timeout = .16

    def __init__(self, status):
        self.owner = threading.Lock()
        self.buffer = queue.Queue(15)
        self.status = status
        self.playing = False
        self.updated = 0

    def mark(self, active):
        if active != self.playing or time.monotonic()-self.updated >= 2:
            self.playing = active
            self.updated = time.monotonic()
            try:
                atomic(self.status,json.dumps(dict(active=active,at=int(time.time()))))
            except OSError:
                pass

    def decode(self, pipe):
        silent = 0
        started = False
        while True:
            block = pipe.read(BLOCK)
            if not block or len(block)%4:
                break
            if any(abs(v[0])>128 for v in struct.iter_unpack("<h",block)):
                silent = 0
                started = True
            else:
                silent += 1
                if silent >= 30:
                    break
                if not started:
                    continue
            self.buffer.put(block,timeout=2)

    def write(self, music, output):
        """Keep the music decoder and any pending crossfade suspended in place."""
        frames = 0
        for pos in range(0,len(music),BLOCK):
            while True:
                try:
                    block = self.buffer.get(timeout=self.gap_timeout if self.playing else 0)
                except queue.Empty:
                    self.mark(False)
                    break
                self.mark(True)
                output.write(block)
                frames += len(block)//4
            output.write(music[pos:pos+BLOCK])
        return frames


# Bound simultaneous memory-hard checks on small senders.
_checks = threading.BoundedSemaphore(1)


def authorised(path, header, keys):
    try:
        scheme, data = header.split(" ",1)
        raw = base64.b64decode(data,validate=True)
        user, password = raw.split(b":",1)
        if scheme.lower()!="basic" or user!=b"source" or not re.fullmatch(r"/[a-zA-Z0-9_-]{1,48}\.mp3",path):
            return False
        expected = json.loads(keys.read_bytes())[path]
        if (not 24<=len(password)<=128 or expected["version"]!="scrypt-v1"
                or len(expected["salt"])!=32 or len(expected["digest"])!=64):
            return False
        if not _checks.acquire(timeout=1):
            return False
        try:
            actual = derive(password.decode("ascii"),bytes.fromhex(expected["salt"]))
            return hmac.compare_digest(actual,bytes.fromhex(expected["digest"]))
        finally:
            _checks.release()
    except (KeyError,TypeError,ValueError,OSError):
        return False


def packets(stream, chunked):
    while True:
        if chunked:
            line = stream.readline(128)
            if not re.fullmatch(rb"[0-9a-fA-F]{1,8}\r\n",line):
                raise ValueError
            left = int(line,16)
            if not left:
                return
            while left:
                data = stream.read1(min(left,4096))
                if not data:
                    raise ValueError
                yield data
                left -= len(data)
            if stream.read(2)!=b"\r\n":
                raise ValueError
        else:
            data = stream.read1(4096)
            if not data:
                return
            yield data


class Input(BaseHTTPRequestHandler):
    session_input = None
    timeout = 6

    def log_message(self,*args):
        pass

    def respond(self,status):
        self.send_response(status)
        if status == 401:
            self.send_header("WWW-Authenticate",'Basic realm="Studio"')
        self.send_header("Connection","close")
        self.end_headers()

    def do_SOURCE(self):
        feed = self.server.feed
        if not authorised(self.path,self.headers.get("Authorization",""),self.server.keys):
            return self.respond(401)
        encoding = self.headers.get("Transfer-Encoding","").lower()
        if encoding not in ("","chunked") or self.headers.get_content_type()!="audio/mpeg":
            return self.respond(415)
        if not feed.owner.acquire(False):
            return self.respond(409)
        try:
            self.session_input = getattr(feed,"pending",None)
            if not feed.buffer.empty() or (hasattr(feed,"pending") and self.session_input is None):
                return self.respond(409)
            if self.headers.get("Expect","").lower()=="100-continue":
                self.wfile.write(b"HTTP/1.1 100 Continue\r\n\r\n")
            self.respond(200)
            self.receive(feed,encoding=="chunked")
        except (OSError,ValueError,subprocess.SubprocessError,queue.Full):
            pass
        finally:
            feed.owner.release()

    do_PUT = do_SOURCE

    def receive(self,feed,chunked):
        cmd = [decoder(),"-nostdin","-v","error","-protocol_whitelist","pipe",
               "-probesize","8192","-analyzeduration","0","-f","mp3","-i","pipe:0",
               "-map","0:a:0","-ar","44100","-ac","2","-f","s16le","pipe:1"]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as proc:
            def upload():
                try:
                    with proc.stdin:
                        for data in packets(self.rfile,chunked):
                            proc.stdin.write(data)
                            proc.stdin.flush()
                except (ValueError,OSError):
                    pass
            thread = threading.Thread(target=upload,daemon=True)
            thread.start()
            try:
                if self.session_input is None:
                    feed.decode(proc.stdout)
                else:
                    feed.decode(proc.stdout,self.session_input)
            finally:
                proc.kill()
                try:
                    self.connection.shutdown(0)
                except OSError:
                    pass
                thread.join(2)


def start(root):
    keys = os.environ.get("MXT_LIVE_KEYS")
    if not keys:
        return None
    server = ThreadingHTTPServer(("0.0.0.0",8091),Input)
    server.keys = Path(keys)
    if os.getenv("MXT_ADHOC"):
        from adhoc_feed import SessionFeed
        server.feed = SessionFeed(root/"live.json")
        for task in (server.feed.heartbeat,server.feed.run):
            threading.Thread(target=task,daemon=True).start()
    else:
        server.feed = Feed(root/"live.json")
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server.feed
