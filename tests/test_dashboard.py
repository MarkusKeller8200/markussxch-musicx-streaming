import io
import json
import threading
import tempfile
from pathlib import Path
import unittest
from contextlib import closing
from http.client import HTTPConnection
from unittest.mock import patch, Mock

import dashboard as d


REVIEW = dict(key="musicx.mix.v1:aa:180000:bb:200000:vote:fade:none:0:0:8:0:0:0:8:0:175:0.1:8",
              vote="dislikeMix", reasons=["bass","sync"])


class ChannelHistoryTest(unittest.TestCase):
    def test_window_uses_completed_mixes_and_distinguishes_fallbacks(self):
        from channel_report import report
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"log"
            self.assertIsNone(report(path,1,5000)["meanCore"])
            plan = dict(event="plan",titles=["A","B"],mode="swap",policy="adaptive",cpuSeconds=2)
            rows = [dict(plan,stamp="1",time=1000,measured=[-5,0,1,0,0]),
                    dict(event="played",stamp="1",time=1600),
                    dict(event="load",time=1700,core=5,maxCore=30,duration=30,peakMiB=123),
                    dict(event="load",time=1800,core=12,maxCore=12,duration=5),
                    dict(plan,stamp="2",time=2100,mode="none"),
                    dict(event="played",stamp="2",time=2500),
                    dict(plan,stamp="3",time=3000,mode="none",failed=True),
                    dict(event="played",stamp="3",time=3500),
                    dict(event="error",time=3610),
                    dict(plan,stamp="4",time=4000,measured=[80]*5),
                    dict(event="vote",stamp="1",time=4100,value="like"),
                    dict(event="vote",stamp="1",time=4200,value="dislike")]
            path.write_text("\n".join(map(json.dumps,rows))+'\n{"truncated":')
            r = report(path,1,5000)
            self.assertEqual((r["completed"],r["full"],r["peak"]),(3,1,5))
            self.assertEqual((r["failures"],r["fallback"],r["errors"]),(1,2,1))
            self.assertEqual((r["covered"],r["meanCore"],r["maxCore"]),(35,6,30))
            self.assertEqual(r["recent"][-1]["vote"],"dislike")
            self.assertEqual(report(path,1,9000)["completed"],0)


class ReviewTest(unittest.TestCase):
    def test_mix_policy_is_opt_in_and_reversible(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(d.telemetry, "DB", Path(folder)/"test.db"):
            self.assertEqual(d.mix_policy(), {"mode": "classic"})
            d.mix_policy({"mode": "adaptive"})
            for invalid in ({"mode": "live"}, {"mode": "adaptive", "live": True}, {}):
                with self.assertRaises(ValueError):
                    d.mix_policy(invalid)
            self.assertEqual(d.mix_policy(), {"mode": "adaptive"})
            d.mix_policy({"mode": "classic"})
            self.assertEqual(d.mix_policy(), {"mode": "classic"})

    def test_probe_status_checks_actual_mount_and_lock(self):
        with patch.object(d.launcher,"probe_running",return_value=True) as running, \
             patch("stream_probe.latest_series",return_value=("private",6,None,"start")) as latest, \
             patch.object(d,"upstream") as upstream:
            self.assertEqual(d.probe_status(),{"state":"running"})
            latest.return_value=None
            self.assertEqual(d.probe_status(),{"state":"waiting"})
            running.return_value=False
            self.assertEqual(d.probe_status(),{"state":"empty"})
            latest.return_value=("private",6,None,"start")
            for source,state in [("other","changed"),("start","paused")]:
                mount=dict(listenurl=d.MOUNT,stream_start_iso8601=source)
                upstream.return_value=io.BytesIO(json.dumps(dict(icestats=dict(source=mount))).encode())
                status=d.probe_status()
                self.assertEqual(status["state"],state)
                self.assertNotIn("private",str(status))
            self.assertEqual(status,dict(state="paused",next=7,goal=10))
            latest.return_value=("private",6,6,"start")
            self.assertEqual(d.probe_status(),{"state":"complete"})

    def test_resume_requires_local_origin_and_explicit_header(self):
        handler=Mock(path="/api/probes/resume",client_address=(d.HOST,1234))
        handler.server.server_port=d.PORT
        host=f"{d.HOST}:{d.PORT}"
        handler.headers={"Host":host,"Origin":"http://"+host}
        with patch.object(d.launcher,"resume_probe",return_value=False) as start:
            d.Monitor.do_POST(handler)
            handler.send_error.assert_called_with(403)
            start.assert_not_called()
            handler.headers["X-MusiCX"]="resume"
            d.Monitor.do_POST(handler)
            handler.send_error.assert_called_with(409)
            start.assert_called_once_with()

    def test_history_pair_uses_timings_and_excludes_private_paths(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.rolling, "TIMINGS", Path(tmp)/"timings"), \
             patch("smartmix.CACHE", Path(tmp)/"cache") as cache:
            tracks = [dict(id=x, ms=181000, path="private", stamp=1, size=7) for x in ("a","b")]
            d.rolling.TIMINGS.write_text(json.dumps(tracks))
            cache.write_text(json.dumps({"a":dict(stamp=1,size=7,bpm=120,path="private"),
                                         "b":dict(stamp=2,size=7,bpm=121)}))
            pair = d.probe_pair(("b","a"))
            self.assertEqual([t["id"] for t in pair], ["b","a"])
            self.assertNotIn("analysis",pair[0])
            self.assertEqual(pair[1]["analysis"]["bpm"],120)
            self.assertNotIn("private",json.dumps(pair))
            with self.assertRaises(KeyError):
                d.probe_pair(("a","c"))

    def test_busy_dashboard_refuses_restart_without_touching_services(self):
        handler = Mock(path="/api/services/dashboard/restart", client_address=(d.HOST, 1234))
        handler.server.server_port = d.PORT
        host = f"{d.HOST}:{d.PORT}"
        handler.headers = {"Host": host, "Origin": "http://" + host, "X-MusiCX": "restart"}
        with patch.object(d.launcher, "request_restart") as restart, \
                patch.object(d.channel_control, "status") as status, \
                patch.object(d.launcher, "running") as running:
            for state, adaptive in [("starting", False), ("live", False), ("stopping", False), ("off", True)]:
                status.return_value = {"status": state}
                running.return_value = adaptive
                handler.send_error.reset_mock()
                d.Monitor.do_POST(handler)
                handler.send_error.assert_called_once_with(409)
                restart.assert_not_called()
            running.return_value = False
            d.Monitor.do_POST(handler)
            restart.assert_called_once_with("dashboard")

    def test_local_restart_only(self):
        handler = Mock(path="/api/services/player/restart", client_address=(d.HOST, 1234))
        handler.server.server_port = d.PORT
        host = f"{d.HOST}:{d.PORT}"
        handler.headers = {"Host": host, "Origin": "http://other.example", "X-MusiCX": "restart"}
        with patch.object(d.launcher, "request_restart") as restart:
            d.Monitor.do_POST(handler)
            handler.send_error.assert_called_with(403)
            restart.assert_not_called()
            handler.headers["Origin"] = "http://" + host
            restart.return_value = False
            d.Monitor.do_POST(handler)
            handler.send_error.assert_called_with(409)
            restart.return_value = True
            d.Monitor.do_POST(handler)
            restart.assert_called_with("player")
            handler.headers_for.assert_called_once_with("application/json", 2)

    def test_measured_review_is_separate_and_replaces_only_its_own_stamp(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.rolling,"STATE",Path(tmp)/"state"):
            d.review_summary(REVIEW)
            probe=dict(mode="none",number=4,ms=None,transition=["aa","bb",175,.1,8])
            linked=dict(REVIEW,key=REVIEW["key"]+":probe:123",probe=probe)
            result=d.review_summary(linked)
            self.assertEqual(result["bad"],2)
            self.assertIsNone(result["probes"][0]["ms"])
            d.review_summary(dict(linked,vote="likeMix",reasons=[]))
            result=d.review_summary()
            self.assertEqual((result["good"],result["bad"],len(result["probes"])),(1,1,1))
            self.assertEqual(result["probes"][0]["reasons"],[])
            key=REVIEW["key"].replace("fade:none","bass:swap")+":sync:probe:124"
            phase=dict(measured=[0,-1,2,None,3],private="ignore")
            result=d.review_summary(dict(linked,key=key,probe=dict(probe,mode="swap",phase=phase,ms=0)))
            self.assertEqual(result["probes"][0]["phase"],dict(measured=phase["measured"]))
            self.assertFalse(result["probes"][0]["approximate"])
            for change in (dict(mode="swap"),dict(number=True),dict(ms=float("nan")),
                           dict(transition=["bb","aa",175,.1,8]),dict(transition=["aa","bb",176,.1,8])):
                with self.assertRaises(ValueError):
                    d.review_summary(dict(linked,probe=dict(probe,**change)))
            with self.assertRaises(ValueError):
                d.review_summary(dict(REVIEW,probe=probe))

    def test_review_variants(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.rolling,"STATE",Path(tmp)/"state"):
            self.assertEqual(d.review_summary()["bad"],0)
            d.review_summary(REVIEW)
            self.assertEqual(d.review_summary(REVIEW),dict(good=0,bad=1,reasons={"bass":1,"sync":1}))
            d.review_summary(dict(REVIEW,vote="likeMix",reasons=[]))
            self.assertEqual(d.review_summary(),dict(good=1,bad=0,reasons={}))
            for field in (dict(key="unknown"),dict(reasons=["text"]),dict(vote="likeMix"),dict(reasons=["bass"]*2)):
                with self.assertRaises(ValueError):
                    d.review_summary(dict(REVIEW,**field))


class DashboardTest(unittest.TestCase):
    def test_playback_handoff(self):
        gate = d.MonitorPlayback()
        self.assertTrue(gate.command("claim","a"))
        self.assertFalse(gate.command("claim","b"))
        result = []
        t = threading.Thread(target=lambda: result.append(gate.command("take","b")))
        t.start()
        self.assertFalse(gate.command("watch","a"))
        self.assertEqual(result,[])
        gate.command("release","a")
        t.join(2)
        self.assertEqual(result,[True])
        gate.command("release","a")
        self.assertFalse(gate.command("claim","c"))
        gate.expires = 0
        self.assertTrue(gate.command("claim","c"))

    def test_test_channel_is_local_and_votes_bind_to_recording(self):
        import channel_control as channel
        port = self.server.server_port
        with patch.object(channel,"comparison",({"stamp":"123"},b"sample")),patch.object(channel,"log") as log:
            for origin,key,stamp,expected in [("https://example.invalid","start","",403),
                    (f"http://{d.HOST}:{port}","like","124",409),
                    (f"http://{d.HOST}:{port}","like","123",200),
                    (f"http://{d.HOST}:{port}","b","123",200)]:
                conn = HTTPConnection(d.HOST,port,timeout=5)
                try:
                    conn.request("POST","/api/test-channel/"+key,headers={
                        "Origin":origin,"X-MusiCX":"test-channel","X-Mix-ID":stamp})
                    response=conn.getresponse()
                    self.assertEqual(response.status,expected)
                    if key=="b":
                        self.assertEqual(response.read(),b"sample")
                finally:
                    conn.close()
            log.assert_called_once_with(dict(event="vote",stamp="123",value="like"))

    def test_shadow_test_only_accepts_local_requests(self):
        info = {"current":{"title":"A"}, "queue":[{"title":"B"}]}
        with patch.object(d,"live_info",return_value=info), patch.object(d,"mix_policy",return_value={"mode":"prefer"}), \
             patch("shadow_mix.render",return_value=({"mode":"swap"},b"audio")) as render:
            port = self.server.server_port
            for origin,expected in [("https://example.invalid",403),(f"http://{d.HOST}:{port}",200)]:
                conn = HTTPConnection(d.HOST,port,timeout=5)
                try:
                    conn.request("POST","/api/shadow-mix",headers={"Origin":origin,"X-MusiCX":"shadow"})
                    res = conn.getresponse()
                    self.assertEqual(res.status,expected)
                    if expected==200:
                        self.assertEqual(res.read(),b"audio")
                        self.assertEqual(json.loads(res.getheader("X-MusiCX-Mix"))["titles"],["A","B"])
                finally:
                    conn.close()
            render.assert_called_once_with(info,"prefer")

    def test_pilot_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.telemetry,"DB",Path(tmp)/"monitor.db"):
            path = "/api/mix-policy"
            port = self.server.server_port
            for token,mode,status in [("traffic","adaptive",403),("mix-policy","live",400),
                                      ("mix-policy","adaptive",200),("mix-policy","classic",200)]:
                conn = HTTPConnection(d.HOST,port,timeout=5)
                try:
                    conn.request("POST",path,json.dumps({"mode":mode}),
                                 {"Origin":f"http://{d.HOST}:{port}","Content-Type":"application/json","X-MusiCX":token})
                    self.assertEqual(conn.getresponse().status,status)
                finally:
                    conn.close()
                self.assertEqual(json.loads(self.get(path)[1])["mode"],mode if status==200 else "classic")

    def test_reviews(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.rolling,"STATE",Path(tmp)/"state"):
            for origin,status in [("https://example.invalid",403),(f"http://{d.HOST}:{self.server.server_port}",200)]:
                conn = HTTPConnection(d.HOST,self.server.server_port,timeout=5)
                try:
                    conn.request("POST","/api/reviews",json.dumps(REVIEW),
                                 {"Origin":origin,"Content-Type":"application/json","X-MusiCX":"review"})
                    self.assertEqual(conn.getresponse().status,status)
                finally:
                    conn.close()
            self.assertEqual(json.loads(self.get("/api/reviews")[1])["bad"],1)

    def test_only_expected_mount(self):
        mount = {"listenurl": "http://localhost:8000/musicx.mp3", "listeners": 0}
        other = dict(mount, listenurl="http://localhost:8000/wrong.mp3", listeners=59)
        for source in (mount, [other, mount]):
            status = d.snapshot({"icestats": {"source": source}})
            self.assertTrue(status["live"])
            self.assertEqual(status["listeners"], 0)
            self.assertNotIn("listenurl", status)
        for source in (None, [], other):
            status = d.snapshot({"icestats": {"source": source}})
            self.assertFalse(status["live"])
            self.assertTrue(status["online"])

    def setUp(self):
        self.server = d.ThreadingHTTPServer((d.HOST, 0), d.Monitor)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, path, headers=None):
        conn = HTTPConnection(d.HOST, self.server.server_port, timeout=5)
        try:
            conn.request("GET", path, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_import_analysis(self):
        result = {"intro":5,"audioCheck":{"status":"ok","issues":[]}}
        from test_mp3_check import sample
        import io
        port = self.server.server_port
        def post(origin):
            with closing(HTTPConnection(d.HOST,port,timeout=6)) as conn:
                conn.request("POST","/api/library/analyse/import/"+track["id"],b"",
                             {"Origin":origin,"X-MusiCX":"analyse"})
                response = conn.getresponse()
                return response.status,response.read()
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.inbox,"ROOT",Path(tmp)/"inbox"), \
             patch.object(d.inbox,"QUALITY",Path(tmp)/"cache.db"), \
             patch.object(d.audio_analysis,"analyse",return_value=result) as run:
            raw = sample(4)
            track = d.inbox.receive(io.BytesIO(raw),len(raw))
            origin = f"http://{d.HOST}:{port}"
            self.assertEqual(post("https://outside.example")[0],403)
            with d.audio_analysis.worker:
                self.assertEqual(post(origin)[0],429)
            self.assertEqual(post(origin)[0],200)
            self.assertEqual(json.loads(post(origin)[1]),result)
            self.assertEqual(run.call_count,1)
            row = d.inbox.listing()["tracks"][0]
            self.assertEqual(row["analysis"],result)
            self.assertEqual(row["check"],track["check"])
            self.assertEqual((d.inbox.ROOT/(track["id"]+".mp3")).read_bytes(),raw)

    def test_mp3_import_roundtrip_and_catalogue_isolation(self):
        from test_mp3_check import sample
        port = self.server.server_port
        origin = f"http://{d.HOST}:{port}"
        def upload(body, **changes):
            headers={"Origin":origin,"Content-Type":"audio/mpeg","X-MusiCX":"import",**changes}
            with closing(HTTPConnection(d.HOST,port,timeout=6)) as conn:
                conn.request("POST","/api/imports",body,headers)
                response=conn.getresponse()
                return response.status,response.read()
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.inbox,"ROOT",Path(tmp)/"inbox"), \
             patch.object(d.inbox,"QUALITY",Path(tmp)/"quality.sqlite3"), \
             patch.object(d.library,"load",return_value=dict(tracks=[],skipped=0)) as catalog:
            audio=sample(4)
            self.assertEqual(upload(b"",Origin="https://outside.example")[0],403)
            self.assertEqual(upload(b"",**{"Content-Type":"text/plain"})[0],415)
            self.assertEqual(upload(b"",**{"Content-Length":str(d.inbox.LIMIT+1)})[0],413)
            self.assertEqual(upload(b"not an mp3")[0],422)
            self.assertEqual(list(d.inbox.ROOT.iterdir()),[])
            status,response=upload(audio)
            self.assertEqual(status,200)
            track=json.loads(response)
            self.assertNotIn("path",track)
            self.assertEqual(track["title"],"")
            self.assertEqual(track["check"]["grade"],"red")
            self.assertEqual(track["check"]["missing"],["title","outro"])
            self.assertEqual(upload(audio)[0],409)
            self.assertEqual(json.loads(self.get("/api/imports")[1])["tracks"],[track])
            self.assertEqual(json.loads(self.get("/api/library")[1])["tracks"],[])
            self.assertEqual(self.get("/api/audio/"+track["id"],{"Range":"bytes=0-9"}),(206,audio[:10]))
            self.assertEqual(self.get("/api/lyrics/"+track["id"]),(200,b"{}"))
            self.assertEqual(self.get("/api/lyrics/"+track["id"],{"Sec-Fetch-Site":"cross-site"})[0],403)
            original=Path(tmp)/"original.mp3"
            original.write_bytes(sample(3))
            entry=d.library.read_track(original)
            catalog.return_value=dict(root=tmp,tracks=[entry],skipped=0)
            self.assertEqual(upload(sample(3))[0],409)
            check=json.loads(self.get("/api/library/"+entry["id"]+"/quality")[1])
            self.assertIn("title",check["missing"])
            self.assertEqual(original.read_bytes(),sample(3))

    def test_quality_lock_released_before_sending_error(self):
        send = d.Monitor.send_error
        observed = []
        def record(handler, status, *args):
            observed.append((status,d.inbox.reader.locked()))
            return send(handler,status,*args)
        with patch.object(d.Monitor,"send_error",record):
            self.assertEqual(self.get("/api/library/quality?ids=invalid")[0],400)
            with d.inbox.reader:
                self.assertEqual(self.get("/api/library/quality?ids="+"a"*24)[0],429)
        self.assertEqual(observed,[(400,False),(429,True)])

    def test_set_catalog_only_fills_matching_missing_durations(self):
        from test_mp3_check import sample
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.rolling,"TIMINGS",Path(tmp)/"times.json"):
            path=Path(tmp)/"track.mp3"
            path.write_bytes(sample(4))
            entry=dict(d.library.read_track(path),ms=None)
            d.rolling.TIMINGS.write_text(json.dumps([dict(entry,ms=33200)]))
            with patch.object(d.library,"load",return_value=dict(tracks=[entry],skipped=0)):
                def row():
                    return json.loads(self.get("/api/library?sets=1")[1])["tracks"][0]
                self.assertEqual(row()["ms"],33200)
                self.assertNotIn("path",row())
                entry["stamp"]+=1
                self.assertIsNone(row()["ms"])
                entry.update(ms=12000,stamp=entry["stamp"]-1)
                self.assertEqual(row()["ms"],12000)

    def test_batch_quality_is_bounded_cached_isolated_and_invalidated(self):
        from test_mp3_check import sample
        with tempfile.TemporaryDirectory() as tmp, patch.object(d.inbox,"QUALITY",Path(tmp)/"checks.sqlite3"):
            path=Path(tmp)/"track.mp3"
            path.write_bytes(sample(4))
            entry=d.library.read_track(path)
            bad=dict(entry,id="b"*24,path=str(Path(tmp)/"missing.mp3"))
            ids=[entry["id"],bad["id"]]
            url="/api/library/quality?ids="
            with patch.object(d.library,"load",return_value=dict(root=tmp,tracks=[entry,bad],skipped=0)):
                self.assertEqual(self.get(url+("bad"))[0],400)
                self.assertEqual(self.get(url+",".join(ids*5))[0],400)
                with d.inbox.reader:
                    self.assertEqual(self.get(url+ids[0])[0],429)
                response,body=self.get(url+",".join(ids))
                self.assertEqual(response,200)
                self.assertNotIn(tmp.encode(),body)
                results=json.loads(body)
                self.assertEqual(results[ids[1]]["grade"],"error")
                self.assertEqual(results[ids[0]]["missing"],["title","outro"])
                with patch.object(d.inbox,"inspect_mp3",side_effect=AssertionError):
                    rows=json.loads(self.get("/api/library?quality=1")[1])["tracks"]
                    self.assertEqual(rows[0]["check"],results[ids[0]])
                    self.assertNotIn("check",json.loads(self.get("/api/library")[1])["tracks"][0])
                    entry["stamp"]+=1
                    self.assertNotIn("check",json.loads(self.get("/api/library?quality=1")[1])["tracks"][0])
                self.assertEqual(json.loads(self.get(url+ids[0])[1])[ids[0]]["missing"],["changed"])
                self.assertEqual(path.read_bytes(),sample(4))

    def test_scope(self):
        for path in d.FILES:
            self.assertEqual(self.get(path)[0], 200)
        for path in ("/admin/stats.xsl", "/../pilot.py", "/compose.yaml"):
            self.assertEqual(self.get(path)[0], 404)
        self.assertEqual(self.get("/", {"Host": "example.invalid"})[0], 403)
        self.assertEqual(self.get("/api/status", {"Sec-Fetch-Site": "cross-site"})[0], 403)

    @patch("dashboard.upstream")
    def test_proxy(self, upstream):
        upstream.return_value = io.BytesIO(b"audio" * 1200)
        self.assertEqual(self.get(d.MOUNT), (200, b"audio" * 1200))
        upstream.assert_called_once_with(d.MOUNT)
        upstream.side_effect = TimeoutError()
        self.assertEqual(self.get(d.MOUNT)[0], 503)
        self.assertFalse(json.loads(self.get("/api/status")[1])["online"])

    def test_listener_clock_is_connection_specific(self):
        import channel_control as channel
        from unittest.mock import patch
        from types import SimpleNamespace
        client = SimpleNamespace(key="second", start=3.25)
        with patch.object(channel, "clients", [client]), patch.object(channel, "cursor", 96000):
            self.assertIsNone(channel.listener_clock("first")["start"])
            self.assertEqual(channel.listener_clock("second")["start"], 3.25)
            self.assertEqual(channel.listener_clock("second")["edge"], 4)
