"""Regression checks with synthetic, local ID3 fixtures only."""
import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import audio_analysis
import mp3_import as inbox
from test_mp3_check import sample


class ImportCache(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        db = self.root / "quality.sqlite3"
        for target,key,value in [(inbox,"ROOT",self.root/"imports"),(inbox,"QUALITY",db),
                                 (inbox.library,"load",lambda:dict(tracks=[],skipped=0))]:
            mock = patch.object(target,key,value)
            mock.start()
            self.addCleanup(mock.stop)
        self.rows = []
        for version in (3,4):
            data = sample(version)
            self.rows.append(inbox.receive(io.BytesIO(data),len(data)))
        self.good = {"audioCheck":{"status":"ok","issues":[],"decodedMs":33000,"deltaMs":0}}

    def test_one_bad_row_does_not_hide_other_tracks_and_can_be_rebuilt(self):
        with patch.object(audio_analysis,"analyse",return_value=self.good) as run:
            for row in self.rows:
                inbox.analyse_track(row["id"],True)
            uid = self.rows[0]["id"]
            for bad in ("{","null","[]",'{"grid":{"stable":true},"audioCheck":{"status":"ok"}}','{"audioCheck":null}','{"audioCheck":{"status":"warning","issues":null}}'):
                with closing(sqlite3.connect(inbox.QUALITY)) as db,db:
                    db.execute("UPDATE audio_bars_v3 SET data=? WHERE uid=?",(bad,uid))
                records = {t["id"]:t for t in inbox.listing()["tracks"]}
                self.assertNotIn("analysis",records[uid])
                self.assertEqual(records[self.rows[1]["id"]]["analysis"],self.good)
                run.reset_mock()
                self.assertEqual(inbox.analyse_track(uid,True),self.good)
                self.assertEqual(inbox.analyse_track(uid,True),self.good)
                run.assert_called_once()

    def test_unreadable_cache_keeps_imports_browsable(self):
        inbox.QUALITY.write_bytes(b"not sqlite"*120)
        result = inbox.listing()
        self.assertEqual(len(result["tracks"]),2)
        self.assertTrue(result["analysisUnavailable"])
        self.assertNotIn(str(self.root),json.dumps(result))
        self.assertEqual(inbox.QUALITY.read_bytes(),b"not sqlite"*120)

    def test_cached_quality_is_checked_per_title(self):
        tracks = [inbox.find(t["id"]) for t in self.rows]
        with closing(sqlite3.connect(inbox.QUALITY)) as db,db:
            db.execute("CREATE TABLE quality (uid TEXT PRIMARY KEY,size INTEGER,stamp INTEGER,payload TEXT)")
            for t,payload in zip(tracks,["{",json.dumps(tracks[1]["check"])]):
                db.execute("INSERT INTO quality VALUES (?,?,?,?)",(t["id"],t["size"],t["stamp"],payload))
        with patch.object(inbox.library,"load",return_value=dict(tracks=tracks,skipped=0)):
            a,b = inbox.quality_catalog()["tracks"]
        self.assertNotIn("check",a)
        self.assertEqual(b["check"],tracks[1]["check"])
