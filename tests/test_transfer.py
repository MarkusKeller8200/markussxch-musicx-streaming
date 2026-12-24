import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import player
import transfer
import worker_analysis
from station_api import Core, digest, encode


class TransferTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        keys = {name:str(i)*48 for i,name in enumerate(("worker","sender","admin"))}
        self.core = Core(self.root,"local",keys)
        self.auth = "Bearer "+keys["worker"]
        self.data = b"x"*(transfer.BLOCK+5)
        self.sha = digest(self.data)
        self.path = "/v1/uploads/"+self.sha
        self.offsets = []

    def fetch(self, method, path, body, role):
        self.assertEqual(role,"worker")
        if "chunk" in json.loads(body):
            self.offsets.append(json.loads(body)["offset"])
        code,result = self.core.dispatch(method,path,self.auth,body)
        self.assertEqual(code,200)
        return result

    def test_resume_and_repeat(self):
        def abort(n):
            self.assertEqual(n,5)
            raise InterruptedError()
        with patch.object(self.core.radio,"duration",return_value=46000):
            with self.assertRaises(InterruptedError):
                transfer.upload(self.fetch,self.sha,self.data,abort)
            self.assertFalse((self.root/(self.sha+".mp3")).exists())
            for _ in range(2):
                self.assertEqual(transfer.upload(self.fetch,self.sha,self.data,lambda n:None),46000)
        self.assertEqual(self.offsets,[0,transfer.BLOCK])
        self.assertEqual((self.root/(self.sha+".mp3")).read_bytes(),self.data)

    def test_invalid(self):
        send = self.core.dispatch
        self.assertEqual(send("POST",self.path)[0],403)
        def post(**fields):
            return send("POST",self.path,self.auth,encode(dict(size=1,**fields)))[0]
        with patch("transfer.shutil.disk_usage") as disk:
            disk.return_value.free = 1
            self.assertEqual(post(),503)
        self.assertEqual(post(chunk="eA==",offset=1,checksum=self.sha),409)
        self.assertEqual(post(chunk="eA==",offset=0,checksum=self.sha),400)
        self.assertEqual(post(chunk="eA==",offset=0,checksum=digest(b"x")),400)
        self.assertTrue((self.root/(self.sha+".invalid")).exists())
        self.assertFalse((self.root/(self.sha+".mp3")).exists())

    def test_manual_cues(self):
        track = dict(track_id="a",schema_version="0.1",sha256=self.sha,duration_ms=5000)
        def send(**fields):
            return self.core.dispatch("PUT","/v1/tracks/a",self.auth,encode(dict(track,**fields)))[0]
        self.assertEqual(send(cues=[{"pos_ms":10}]),200)
        self.assertEqual(send(),409)
        self.assertEqual(send(cues=[{"pos_ms":10}]),200)

    def test_cache(self):
        path=self.root/"track.mp3"
        path.write_bytes(self.data)
        with patch.dict(os.environ,MXT_JOBS=str(self.root)), patch("audio_analysis.analyse",
                return_value={"audioCheck":{"status":"warning"}}) as analyse:
            def run():
                return worker_analysis.analyse(path,self.sha,dict(ms=41000,bpm=None))
            self.assertIsNone(run())
            run()
            self.assertEqual(analyse.call_count,1)
            (self.root/(self.sha+".json")).write_bytes(b"{")
            run()
            self.assertEqual(analyse.call_count,2)

    def test_permission(self):
        uid = self.sha[:24]
        path = self.root/"title.mp3"
        path.write_bytes(self.data)
        permit = self.root/"permit.json"
        catalog = dict(root=str(self.root),tracks=[dict(id=uid,path=str(path))])
        with patch.dict(os.environ,MXT_LYRICS_FILE=str(permit)), patch.object(
                player.dashboard.library,"load",return_value=catalog), patch.object(
                player.dashboard.lyrics,"read",return_value={"text":"Test"}) as read:
            self.assertFalse(player.approved(uid))
            permit.write_bytes(encode({uid:self.sha}))
            self.assertEqual(player.approved(uid),{"text":"Test"})
            path.write_bytes(b"changed")
            self.assertFalse(player.approved(uid))
            read.assert_called_once()
