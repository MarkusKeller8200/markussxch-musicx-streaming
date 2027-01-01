"""Gate DJ uploads and approved PCM from the isolated adapter before the live queue."""
from dataclasses import dataclass
import os
import sqlite3
import struct
import scheduled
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


@dataclass(frozen=True)
class Announcement:
    audio: bytes
    offset: int
    total: int
    returning: bool
    duck: int

    def mix(self,bed,used):
        """Mix one fragment, preserving stereo alignment across decoder reads."""
        gain = 10**(-self.duck/20)
        ramp = min(RATE//12,self.total//4)
        out = bytearray(len(bed))
        for pos in range(0,len(bed),4):
            frame = (self.offset+used+pos)//4
            if self.returning:
                frame = self.total//4-1-frame
            level = gain if frame>=ramp else 1-(1-gain)*frame/ramp
            for channel in (0,2):
                i = pos+channel
                music = struct.unpack_from("<h",bed,i)[0]
                voice = struct.unpack_from("<h",self.audio,used+i)[0]
                sample = round(music*level)+voice
                struct.pack_into("<h",out,i,max(-32768,min(32767,sample)))
        return out


class SessionFeed(Feed):
    def __init__(self,status):
        super().__init__(status)
        self.state = status.with_name("adhoc-status.json")
        self.ident = read()["id"]  # Never replay an old start on boot.
        self.label = "Bereit"
        self.busy = False
        self.pending = None
        self.overlay = None
        self.used = 0

    def write(self,music,output):
        # Only the live portion suspends the decoder and extends the timeline.
        pos = extra = 0
        while pos<len(music):
            if self.overlay is None:
                try:
                    part = self.buffer.get(timeout=self.gap_timeout if self.playing else 0)
                except queue.Empty:
                    self.mark(False)
                    output.write(music[pos:pos+BLOCK])
                    pos += BLOCK
                    continue
                self.mark(True)
                if not isinstance(part,Announcement):
                    output.write(part)
                    extra += len(part)//4
                    continue
                self.overlay = part
                self.used = 0
            count = min(len(music)-pos,len(self.overlay.audio)-self.used)
            output.write(self.overlay.mix(music[pos:pos+count],self.used))
            self.used += count
            pos += count
            if self.used==len(self.overlay.audio):
                self.overlay = None
        return extra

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
                elif (os.getenv("MXT_SCHEDULED")=="1" and not self.playing
                      and self.buffer.empty() and self.overlay is None):
                    scheduled.poll(self,remote,Announcement)
            except INVALID+(queue.Full,sqlite3.Error) as error:
                print("DJ session failed:",type(error).__name__,flush=True)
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
            def overlay(audio,offset,total,returning):
                return Announcement(audio,offset,total,returning,row.get("duck",12))
            result = []
            for block in transition(intro,signal(),outro,row["minutes"]*60*RATE,
                                    abort,result.append,live=True,overlay=overlay):
                self.label = "Auf Sendung"
                self.buffer.put(block,timeout=2)
            print("DJ session ended:",*result,flush=True)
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
