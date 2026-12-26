"""Disposable HTTPS test station on loopback only. No configurable destination."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.client import HTTPSConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ssl
from threading import Thread, Event
from queue import Queue, Empty, Full
import time

from relay_sequence import BLOCK
from datetime import date, datetime, timezone
from contextlib import closing
import sqlite3

from relay_plan import planned
from relay_sources import approved


@contextmanager
def station(folder, tone):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/test":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type","application/octet-stream")
            self.end_headers()
            # Send in real time, then drop the connection before the scheduled end.
            for pos in range(0,len(tone),BLOCK):
                self.wfile.write(tone[pos:pos+BLOCK])
                time.sleep(.1)
        def log_message(self,*args):
            pass

    server = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    server.minimum_version = ssl.TLSVersion.TLSv1_3
    server.load_cert_chain(folder/"cert.pem",folder/"key.pem")
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as http:
        http.socket = server.wrap_socket(http.socket,server_side=True)
        thread = Thread(target=http.serve_forever,daemon=True)
        thread.start()
        try:
            yield http.server_port
        finally:
            http.shutdown()
            thread.join()


def receive(port, context):
    connection = HTTPSConnection("127.0.0.1",port,context=context,timeout=1)
    try:
        connection.connect()
        assert connection.sock.version()=="TLSv1.3"
        print("Test station negotiated TLS 1.3",flush=True)
        connection.request("GET","/test")
        with connection.getresponse() as response:
            if response.status != 200 or response.getheader("Content-Type") != "application/octet-stream":
                raise ValueError("unexpected test source")
            while True:
                data = response.read(BLOCK)
                if not data:
                    return
                yield data
    except HTTPException as exc:
        raise OSError("station interrupted") from exc
    finally:
        connection.close()


def latest(source):
    """Bound pre-roll while the local intro plays. Never replay the whole intro delay."""
    queue = Queue(maxsize=2)
    closing = Event()
    def read():
        try:
            for block in source:
                if closing.is_set():
                    return
                try:
                    queue.put_nowait(block)
                except Full:
                    try:
                        queue.get_nowait()
                    except Empty:
                        pass
                    queue.put_nowait(block)
        except (OSError,ValueError):
            pass
        finally:
            source.close()
            while not closing.is_set():
                try:
                    queue.put(None,timeout=.1)
                    break
                except Full:
                    pass
    thread = Thread(target=read,daemon=True)
    thread.start()
    try:
        while True:
            try:
                data = queue.get(timeout=1.5)
            except Empty:
                raise TimeoutError from None
            if data is None:
                return
            yield data
    finally:
        closing.set()
        thread.join(timeout=2)


def verify_busy(folder,snapshot):
    # The sender refused a competing authenticated PUT while SOURCE owned the input.
    ledger = folder.parent/"busy-log.sqlite3"
    instant = datetime(2027,1,4,11,tzinfo=timezone.utc).timestamp()-3
    def forbidden(_):
        raise AssertionError("source contacted despite busy studio")
    clips = {"a"*24:b"\x00\x12"*(BLOCK*15),"b"*24:b"\x00\x22"*(BLOCK*15)}
    result = planned(snapshot,"trial",date(2027,1,4),ledger=ledger,clips=clips,
                     catalog=lambda:approved(folder.parent/"relay"/"approved.json"),
                     source=forbidden,busy=lambda:True,wall=lambda:instant)
    assert not list(result)
    with closing(sqlite3.connect(ledger)) as db:
        assert db.execute("SELECT result FROM relay_log").fetchall()==[("studio_busy",)]
    print("Active DJ retained input, competing occurrence skipped",flush=True)


def write_clip(path, pcm):
    import wave
    with wave.open(str(path),"wb") as f:
        f.setparams((2,2,44100,0,"NONE",""))
        f.writeframes(pcm)


def packets(studio, folder, context, selection, news):
    from relay_dispatch import dispatch
    ledger = folder.parent/"relay-log.sqlite3"
    catalog = folder.parent/"relay"/"approved.json"
    with station(folder,news) as port:
        audio = latest(receive(port,context))
        encoder = studio("exec","-T","player","ffmpeg","-v","error","-probesize","32",
                         "-analyzeduration","1","-f","s16le",
                         "-ar","44100","-ac","2","-i","pipe:0","-b:a","192k","-f","mp3",
                         "-flush_packets","1","pipe:1",stream=True)
        def write():
            with encoder.stdin:
                providers = {"https://news.radio.example/live":audio}
                sequence = dispatch(selection,catalog.parent/"schedule.json",ledger,catalog.parent,
                                    catalog=lambda:approved(catalog),source=providers.__getitem__,
                                    busy=lambda:False)
                first = True
                for block in sequence:
                    if first:
                        delta = time.time()-selection[2]
                        assert 0<=delta<.5, delta
                        print("Real clock WAV intro started, delay ms:",round(delta*1000),flush=True)
                        first = False
                    encoder.stdin.write(block)
                    encoder.stdin.flush()
                    time.sleep(len(block)/BLOCK*.1)
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                writer = pool.submit(write)
                with encoder.stdout:
                    initial = True
                    while data := encoder.stdout.read1(2400):
                        if initial:
                            lag = time.time()-selection[2]
                            print("First encoded packet after cue, ms:",round(lag*1000),flush=True)
                            assert 0<=lag<2, lag
                            initial = False
                        yield data
                writer.result()
            assert encoder.wait(timeout=5)==0
            with closing(sqlite3.connect(ledger)) as db:
                assert db.execute("SELECT result FROM relay_log").fetchall()==[("interrupted",)]
            print("Persisted portal plan and station ledger OK",flush=True)
            print("Scheduled HTTPS fixture disconnected, return jingle sent",flush=True)
        finally:
            audio.close()
            if encoder.poll() is None:
                encoder.kill()
                encoder.wait()
