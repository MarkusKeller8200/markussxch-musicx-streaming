import io
import json
from types import SimpleNamespace
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import build_info
import pilot_measure
from local_playout import utc_ms
from radio_files import decoder
from station_api import API, ROUTES, Core, digest, encode
from station_node import Sender, pcm

START = "2026-12-23T12:00:00Z"
KEYS = {k:str(i)*48 for i,k in enumerate(("worker","sender","admin"))}
PREFIX = "/v1/stations/local"


class StationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("core","sender"):
            (self.root/name).mkdir()
        self.core = Core(self.root/"core","local",KEYS)
        self.node = Sender(self.root/"sender","local",self.fetch)
        self.downloads = 0

    def fetch(self, method, path, body=None, role="sender"):
        code, value = self.core.dispatch(method,path,"Bearer "+KEYS[role],body or b"")
        if path.startswith("/v1/media/") and method=="GET":
            self.downloads += 1
        if code!=200:
            raise OSError(code)
        return value

    def test_wire(self):
        spec = json.loads((build_info.ROOT/"docs/openapi.json").read_bytes())
        self.assertEqual({(p,method) for p,verbs in spec["paths"].items() for method in verbs},
                         {(p,m.lower()) for m,p,role,kind in ROUTES})
        for path,expected in [("/v1/status",200),(PREFIX+"/events",403),("/v2/status",404)]:
            payload = f"GET {path} HTTP/1.0\r\nHost: localhost\r\n\r\n".encode()
            output = bytearray()
            connection = SimpleNamespace(makefile=lambda mode,n: io.BytesIO(payload),
                                         settimeout=lambda s:None, sendall=output.extend)
            with patch.object(API,"log_message"):
                API(connection,("127.0.0.1",1),SimpleNamespace(core=self.core))
            self.assertIn(f"HTTP/1.0 {expected}".encode(),output)
            self.assertNotIn(KEYS["admin"].encode(), output)

    def test_scope(self):
        send = self.core.dispatch
        self.assertEqual(send("GET","/v1/status")[0],200)
        p = PREFIX+"/plans/latest"
        for method,path,role,expected in [
            ("GET",p,"worker",403),("PUT",p,"sender",403),
            ("GET",p.replace("local","other"),"sender",404),
            ("GET",p.replace("v1","v2"),"sender",404),
            ("PUT",p,"admin",400),("PUT","/v1/tracks/t","worker",400),
            ("POST",PREFIX+"/events","sender",400)]:
            self.assertEqual(send(method,path,"Bearer "+KEYS[role],b"{}")[0],expected)
        self.assertEqual(send("GET",p)[0],403)
        self.assertEqual(send("GET",p,"Bearer unknown")[0],403)
        body = dict(schema_version="0.1",sha256="a"*64,duration_ms=2000)
        self.assertTrue(json.loads(self.fetch("PUT","/v1/tracks/t",encode(body),"worker"))["upload"])
        self.assertEqual(send("PUT","/v1/media/"+"a"*64,"Bearer "+KEYS["worker"],b"bad")[0],400)
        with self.assertRaises(ValueError):
            Core(self.root/"core","local",dict(KEYS,admin=KEYS["worker"]))

    def test_no_gui(self):
        subprocess.run([sys.executable,"-B","-c",
                        "import sys, station_node, player; assert 'dashboard' not in sys.modules"],check=True)

    def test_info(self):
        build_info_script = Path(build_info.__file__)
        subprocess.run([sys.executable,str(build_info_script),"--check"],check=True)
        html = build_info.panel()
        self.assertNotIn("Unveröffentlicht",html)
        self.assertIn("GNU GENERAL PUBLIC LICENSE",html)
        self.assertIn("MarKusSX", html)
        self.assertNotIn("/releases/tag/None",html)
        with patch.object(build_info,"notes",return_value=[("0.3.0","2026-12-23","<script>")]), \
             patch.object(build_info,"metadata",return_value=dict(version="0.3.0",label="beta",
                          tag="v0.3.0",commit="a"*40,dirty=False)):
            page = build_info.panel()
            self.assertIn("&lt;script&gt;",page)
            self.assertIn("/releases/tag/v0.3.0",page)

    def test_build_variants(self):
        for version,tag,dirty,label in [
                ("1.0.0","v1.0.0",False,"Stabil"),
                ("1.0.0-beta","v1.0.0-beta",False,"Vorabversion"),
                ("1.0.0","",False,"Entwicklung"),
                ("1.0.0","v1.0.0",True,"Lokal geändert")]:
            with tempfile.TemporaryDirectory() as folder, patch.object(build_info,"ROOT",Path(folder)):
                root=Path(folder)
                (root/"VERSION").write_text(version)
                (root/"BUILD.json").write_bytes(encode(dict(version=version,tag=tag,dirty=dirty,commit="f"*40)))
                (root/"project.json").write_bytes(encode(dict(repository="https://example.org/project")))
                rendered=build_info.panel()
                self.assertIn(label,rendered)
                self.assertEqual("/releases/tag/" in rendered,bool(tag and not dirty))
                self.assertIn("keine veröffentlichten Hinweise",rendered)
                self.assertNotIn("Projektseite",rendered)
                self.assertNotIn("127.0.0.1",rendered)
                self.assertNotIn(str(root),rendered)

    @unittest.skipUnless(decoder(),"requires FFmpeg")
    def test_silence(self):
        for source in ("sine=d=3","anullsrc=d=3"):
            audio = subprocess.check_output([decoder(),"-v","error","-f","lavfi",
                                             "-i",source,"-f","mp3","pipe:1"])
            alerts = []
            def listen():
                with pilot_measure.monitor(lambda **row:alerts.append(row)) as output:
                    output.write(audio)
            if source.startswith("sine"):
                listen()
                self.assertFalse(alerts)
            else:
                with self.assertRaisesRegex(ValueError,"Silence"):
                    listen()
                self.assertEqual(len(alerts),1)

    @unittest.skipUnless(decoder(),"requires FFmpeg")
    def test_real_audio_offline_recovery(self):
        entries = []
        for i in range(3):
            data = subprocess.check_output([decoder(),"-v","error","-f","lavfi","-i",
                f"sine=frequency={440+i*110}:duration=3","-f","mp3","pipe:1"])
            sha = digest(data)
            self.fetch("PUT","/v1/media/"+sha,data,"worker")
            entries.append(dict(entry_id=str(i),track_id=str(i),sha256=sha,
                                in_ms=100,out_ms=2100,overlap_next_ms=500 if i==0 else 0))
        p = dict(station_id="local",schema_version="0.1",starts_at=START,revision=1,entries=entries)
        def publish(plan):
            self.fetch("PUT",PREFIX+"/plans/latest",encode(plan),"admin")
        publish(p)
        node = self.node
        with patch.object(node,"fetch",side_effect=lambda m,u,*a:b"broken" if "/media/" in u else self.fetch(m,u,*a)):
            with self.assertRaises(ValueError):
                node.sync()
        self.assertIsNone(node.radio.state["pending"])
        self.assertTrue(node.sync())
        self.assertFalse(node.sync())
        self.assertEqual(self.downloads,3)
        node.radio.approve([dict(entries[-1],artist="tone")])
        node.radio.repeat_emergency = True
        node.fetch = lambda *a: (_ for _ in ()).throw(TimeoutError())
        with self.assertRaises(TimeoutError):
            node.sync()
        clock = utc_ms(START)
        tail = b""
        audio = bytearray()
        for _ in entries:
            e = node.take(clock)
            stream = pcm(node.root,e,tail)
            while True:
                try:
                    audio.extend(next(stream))
                except StopIteration as done:
                    tail = done.value
                    break
            clock = e["next_at"]
        self.assertEqual(len(audio),int(5.5*44100)*4)
        self.assertTrue(any(audio[44100*6:44100*7]))
        encoded = subprocess.check_output([decoder(),"-v","error","-f","s16le","-ar","44100",
            "-ac","2","-i","pipe:0","-c:a","libmp3lame","-b:a","192k","-f","mp3","pipe:1"],input=audio)
        played = subprocess.check_output([decoder(),"-v","error","-f","mp3","-i","pipe:0",
                                          "-f","s16le","pipe:1"],input=encoded)
        self.assertAlmostEqual(len(played)/176400,5.5,delta=.1)
        fallback = node.take(clock)
        self.assertTrue(fallback["fallback"])
        # Simulate a crash after saving the cursor but before persisting the notification.
        (node.outbox/f"{fallback['sequence']:020d}.json").unlink()
        node = Sender(node.root,"local",self.fetch)
        publish(dict(p,revision=2,starts_at="2026-12-23T12:00:08Z"))
        node.sync()
        self.assertEqual(self.downloads,3)
        self.assertTrue(node.take(utc_ms(START)+9000)["recovered"])
        node.sync()
        events = json.loads(self.fetch("GET",PREFIX+"/events",None,"admin"))
        self.assertEqual(len(events),5)
        self.assertFalse(json.loads(self.fetch("POST",PREFIX+"/events",encode(events[0])))["accepted"])
        with self.assertRaises(OSError):
            publish(p)
        Sender(node.root,"local",self.fetch).sync()
        self.assertEqual(len(json.loads(self.fetch("GET",PREFIX+"/events",None,"admin"))),5)
        publish(dict(p,revision=3,starts_at="2026-12-23T12:00:10Z"))
        node.sync()
        self.assertEqual(node.take(node.radio.state["next"])["track_id"],"1")
