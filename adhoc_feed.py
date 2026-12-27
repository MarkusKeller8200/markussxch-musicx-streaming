"""Gate DJ uploads and approved PCM from the isolated adapter before the live queue."""
from http.client import HTTPConnection, HTTPException
import json
import queue
import threading
import time

from adhoc import DIRECT, check, read, validate
from live_input import Feed, BLOCK
from radio_files import atomic
from relay_sequence import RATE, transition, audible

INVALID = (OSError,ValueError,KeyError,TypeError,OverflowError,RecursionError,HTTPException)


class SessionFeed(Feed):
    def __init__(self,status):
        super().__init__(status)
        self.state = status.with_name("adhoc-status.json")
        self.ident = read()["id"]  # Never replay an old start on boot.
        self.label = "Bereit"
        self.busy = False
        self.pending = None

    gap_timeout = .6

    def heartbeat(self):
        while True:
            try:
                atomic(self.state,json.dumps(dict(at=time.time(),id=self.ident,
                    label=self.label,busy=self.busy)))
            except OSError:
                pass
            time.sleep(1)

    def decode(self,pipe,pending=None):
        # An authenticated upload belongs to one armed session only.
        if not pending or pending is not self.pending:
            return
        samples,done = pending
        try:
            pump(pipe,samples,done)
        finally:
            done.set()

    def run(self):
        while True:
            try:
                row = read()
                if row["id"]!=self.ident and self.buffer.empty() and not self.playing:
                    self.busy = True
                    self.ident = row["id"]
                    self.label = "Bereit"
                    if row["source"] and 0<=time.time()-row["at"]<10:
                        self.session(row)
            except INVALID+(queue.Full,):
                self.label = "Abgelehnt – Quelle, Zeiten und Jingles prüfen"
            finally:
                self.busy = False
            time.sleep(.25)

    def session(self,row):
        intro,outro = validate(row)
        samples,done = queue.Queue(3),threading.Event()
        self.label = "Warte auf Ton"
        def stopped():
            try:
                return read()["id"]!=row["id"]
            except INVALID:
                return True
        if row["source"]==DIRECT:
            self.pending = samples,done
        else:
            threading.Thread(target=remote,args=(row["id"],samples,done),daemon=True).start()
        try:
            deadline = time.monotonic()+60
            while time.monotonic()<deadline and not stopped() and not done.is_set():
                try:
                    first = samples.get(timeout=.1)
                except queue.Empty:
                    continue
                if audible(first):
                    break
            else:
                self.label = "Keine Übernahme"
                return
            def signal():
                yield first
                while not done.is_set():
                    try:
                        yield samples.get(timeout=.35)
                    except queue.Empty:
                        return
            end = time.monotonic()+row["minutes"]*60+len(intro)/(4*RATE)
            next_check = 0
            def abort():
                nonlocal next_check
                now = time.monotonic()
                if stopped() or done.is_set() or now>=end:
                    return True
                if now>=next_check:
                    try:
                        check(row,end-now+len(outro)/(4*RATE),time.time())
                    except INVALID:
                        return True
                    next_check = now+1
                return False
            result = []
            for block in transition(intro,signal(),outro,row["minutes"]*60*RATE,
                                    abort,result.append,live=True):
                self.label = "Auf Sendung"
                self.buffer.put(block,timeout=2)
            self.label = "Rückkehr zum Auto-DJ"
            self.pending = None
            done.set()
            while not self.buffer.empty() or self.playing:
                time.sleep(.1)
            self.label = "Beendet"
        finally:
            self.pending = None
            done.set()


def pump(pipe,samples,done):
    while not done.is_set():
        data = pipe.read(BLOCK)
        if not data or len(data)%4:
            break
        try:
            samples.put_nowait(data)
        except queue.Full:
            try:
                samples.get_nowait()
            except queue.Empty:
                pass
            samples.put_nowait(data)


def remote(ident,samples,done):
    client = HTTPConnection("adhoc-source",8094,timeout=5)
    try:
        client.request("GET","/"+ident)
        with client.getresponse() as response:
            if response.status==200:
                pump(response,samples,done)
    except INVALID:
        pass
    finally:
        done.set()
        client.close()
