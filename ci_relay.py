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
from relay_slot import slot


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

    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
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


def packets(studio, folder, context, intro, news, outro):
    reports = []
    with station(folder,news) as port:
        audio = latest(receive(port,context))
        encoder = studio("exec","-T","player","ffmpeg","-v","error","-f","s16le",
                         "-ar","44100","-ac","2","-i","pipe:0","-b:a","192k","-f","mp3",
                         "-flush_packets","1","pipe:1",stream=True)
        def write():
            with encoder.stdin:
                cue = time.monotonic()+.3
                sequence = slot(cue+3,cue+9,intro,audio,outro,approved=lambda:True,
                                busy=lambda:False,report=reports.append,live=True)
                for block in sequence:
                    encoder.stdin.write(block)
                    encoder.stdin.flush()
                    time.sleep(len(block)/BLOCK*.1)
        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                writer = pool.submit(write)
                with encoder.stdout:
                    while data := encoder.stdout.read1(2400):
                        yield data
                writer.result()
            assert encoder.wait(timeout=5)==0
            assert reports==["interrupted"], reports
            print("Scheduled HTTPS fixture disconnected, return jingle sent",flush=True)
        finally:
            audio.close()
            if encoder.poll() is None:
                encoder.kill()
                encoder.wait()
