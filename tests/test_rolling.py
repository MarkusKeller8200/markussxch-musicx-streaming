import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import autodj
import dashboard
import dj_tags
import runpy
import rolling

choose = runpy.run_path(str(Path(__file__).resolve().parents[1]/"pilot"/"next_track.py"))["choose"]


def songs():
    return [dict(id=f"{i:024x}", artist=f"Band {i%20}", title=f"Song {i}",
                 genre="A", key="8A", bpm=122+i%4, ms=360000, grid=None, cues=[])
            for i in range(650)]


class RadioTests(unittest.TestCase):
    def test_horizon_and_refill(self):
        pool = songs()
        first = rolling.build(pool, [], "auto", 0, seed=7)
        self.assertGreaterEqual(rolling.duration(first), 49*rolling.HOUR)
        new = rolling.build(pool, first[1:], "auto", 356, seed=3,
                            history=[autodj.identity(first[0])], previous=first[:1])
        self.assertEqual(first[1:], new[:len(first)-1])
        self.assertNotIn(first[0]["id"], [t["id"] for t in new])
        self.assertEqual(len(set(t["id"] for t in new)),len(new))
        for i,t in enumerate(new):
            self.assertNotIn(t["artist"], [x["artist"] for x in new[max(0,i-6):i]])
            if i:
                self.assertTrue(autodj.compatible(new[i-1],t))

    def test_profile(self):
        self.assertEqual([rolling.profile_at(h,"auto") for h in (1,2,8,9,17,18)],
                         ["club","soft","soft","day","day","club"])
        plan = rolling.build(songs(), [], "club", 0, hours=1)
        switched = rolling.build(songs(), plan[:4], "soft", 0, hours=1)
        self.assertEqual(switched[:4],plan[:4])
        self.assertEqual(switched[4]["profile"],"soft")
        with self.assertRaises(ValueError):
            rolling.build([], [], "auto", 0)

    def test_playlist_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/"list"
            cursor = Path(tmp)/"cursor"
            file.write_text("/music/1.mp3\n/music/2.mp3\n")
            self.assertEqual(choose(file,cursor),"/music/1.mp3")
            file.write_text("/music/1.mp3\n/music/3.mp3\n")
            self.assertEqual(choose(file,cursor),"/music/3.mp3")
            self.assertEqual(choose(file,cursor),"/music/1.mp3")
            file.write_text("/music/../a.mp3")
            with self.assertRaises(ValueError):
                choose(file,cursor)

    def test_grid_and_cues(self):
        data = b"\1\1"+base64.b64encode(b"\1\1CUE\0\0\0\0\6\0\0\0\0\3\xe8")
        frames = [("GEOB",b"\0mime\0\0Serato Markers2\0"+data,0),
                  ("TXXX",b"\3TAGSTUDIO_BEATGRID\0bpm=124; first=0.25; conf=0.8",0)]
        with patch("music_library.frames",return_value=frames):
            meta = dj_tags.read(Path(__file__),5000)
        self.assertEqual(meta["grid"]["first"],0.25)
        self.assertEqual(meta["cues"],[1000])
        self.assertEqual(dj_tags.cues(b"bad"),[])

    def test_radio_snapshot(self):
        plan = dict(mode="auto",tracks=songs()[:20])
        source = dict(server_name="MusiCX Radio",title="Band 3 - Song 3",listenurl=dashboard.MOUNT)
        with patch("rolling.load",return_value=plan):
            data = dashboard.snapshot({"icestats":{"source":source}})
        self.assertEqual(data["radio"]["index"],3)
        self.assertEqual(data["rotation"]["count"],16)
        self.assertEqual(data["queue"],plan["tracks"][4:7])


class QueueTests(unittest.TestCase):
    def setUp(self):
        import smartmix
        import json
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = self.folder = Path(tmp.name)
        pool = self.pool = [dict(t, album="", year="", size=1, stamp=1, picture=None, profile="day",
                                ms=3600000, outro_ms=3500000) for t in songs()[:75]]
        self.tracks = pool[:54]
        for t in pool:
            (folder/(t["id"]+".mp3")).write_bytes(b"x")
        self.state = folder/"rolling.json"
        self.state.write_text(json.dumps(dict(folder=str(folder), mode="auto", tracks=self.tracks, history=[])))
        (folder/"rotation.m3u").write_text("old")
        (folder/"mix.json").write_text("{}")
        for mock in [patch.object(rolling,"STATE",self.state),patch.object(smartmix,"CACHE",folder/"cache"),
                     patch.object(rolling,"pool_data",return_value=(pool,folder))]:
            mock.start()
            self.addCleanup(mock.stop)
        base = [t["id"] for t in self.tracks[:12]]
        self.edit = dict(session="now",base=base,ids=base[:4]+[pool[60]["id"],base[6],base[5]]+base[7:])

    def live(self):
        return dict(live=True,server_name="MusiCX Smart",stream_start_iso8601="now",
                    current=self.tracks[0],radio=dict(preview=self.tracks[:12]))

    def test_smart_queue_and_refill(self):
        import json
        fixed = ["/music/"+t["id"]+".mp3" for t in self.tracks[:4]]
        (self.folder/"mix.json").write_text(json.dumps({fixed[0]:dict(next=fixed[1],fade=7)}))
        rolling.reorder(self.edit,self.live)
        state = rolling.load()
        ids = [t["id"] for t in state["tracks"]]
        self.assertEqual(ids[:12],self.edit["ids"])
        self.assertNotIn(self.edit["base"][4],ids)
        self.assertGreaterEqual(rolling.duration(state["tracks"]),51.5*rolling.HOUR)
        paths=(self.folder/"rotation.m3u").read_text().splitlines()
        self.assertEqual(paths,["/music/"+uid+".mp3" for uid in ids])
        pairs=json.loads((self.folder/"mix.json").read_text())
        self.assertEqual(pairs[paths[0]]["fade"],7)
        self.assertNotIn(paths[1],pairs)
        self.assertEqual(pairs[paths[3]]["next"],paths[4])
        self.assertEqual(pairs[paths[4]]["next"],paths[5])
        cursor=self.folder/"cursor"
        cursor.write_text(paths[3])
        self.assertIn(paths[4],choose(self.folder/"rotation.m3u",cursor))

    def test_stale_or_protected_edits(self):
        ids=self.edit["ids"]
        for bad in [ids[::-1],ids+ids[-1:],ids[:3],ids[:4]+["../bad"]]:
            with self.assertRaises(ValueError):
                rolling.reorder(dict(self.edit,ids=bad),self.live)
        live=iter([self.live(),dict(self.live(),current=self.tracks[1])])
        with self.assertRaises(RuntimeError):
            rolling.reorder(self.edit,lambda:next(live))
        self.assertEqual((self.folder/"rotation.m3u").read_text(),"old")
        self.assertFalse(rolling.lock.locked())

    def test_write_failure_restores_rotation(self):
        original=rolling.atomic
        before=self.state.read_bytes()
        def fail(path,value):
            if path.name=="rotation.m3u":
                raise OSError()
            original(path,value)
        with patch.object(rolling,"atomic",fail), self.assertRaises(OSError):
            rolling.reorder(self.edit,self.live)
        self.assertEqual(before,self.state.read_bytes())
        self.assertEqual((self.folder/"mix.json").read_text(),"{}")
        self.assertEqual((self.folder/"rotation.m3u").read_text(),"old")

    def test_endpoint_requires_local_origin_and_fresh_session(self):
        from email.message import Message
        from io import BytesIO
        import json
        from unittest.mock import Mock
        handler = Mock()
        handler.path = "/api/queue"
        handler.client_address = ("127.0.0.1", 50000)
        handler.server.server_port = 18081
        handler.headers = Message()
        handler.headers["Host"] = "127.0.0.1:18081"
        handler.headers["Content-Type"] = "application/json"
        handler.headers["X-MusiCX"] = "queue"
        dashboard.Monitor.do_POST(handler)
        handler.send_error.assert_called_with(403)
        handler.headers["Origin"] = "http://127.0.0.1:18081"
        with patch.object(dashboard,"live_info",self.live):
            for session in ("old","now"):
                body = json.dumps(dict(self.edit,session=session)).encode()
                del handler.headers["Content-Length"]
                handler.headers["Content-Length"] = str(len(body))
                handler.rfile = BytesIO(body)
                handler.wfile = BytesIO()
                dashboard.Monitor.do_POST(handler)
                if session=="old":
                    handler.send_error.assert_called_with(409)
                else:
                    self.assertGreaterEqual(json.loads(handler.wfile.getvalue())["tracks"],52)
