"""Only generated test tones, temporary folders and in-memory archives."""
import base64
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

import mp3_import as inbox
import radio_files


def archive(items):
    raw = io.BytesIO()
    with ZipFile(raw, "w", ZIP_DEFLATED) as z:
        for name, data in items:
            z.writestr(name, data)
    return raw.getvalue()


class ZipImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for mock in (patch.object(inbox, "ROOT", self.root/"inbox"),
                     patch.object(inbox.library, "load", return_value={"tracks":[]})):
            mock.start()
            self.addCleanup(mock.stop)

    def test_limits_and_short_reads(self):
        for data in (b"not zip", archive([("../bad.mp3",b"x")]),
                     archive([("cover.png",b"x")]),
                     archive([(str(i)+".mp3",b"x") for i in range(33)])):
            with self.assertRaises(ValueError):
                inbox.receive_zip(io.BytesIO(data), len(data))
        data=archive([("a.mp3",b"x")])
        with self.assertRaises(ValueError):
            inbox.receive_zip(io.BytesIO(data[:-3]), len(data))
        self.assertFalse(inbox.ROOT.exists())

    @unittest.skipUnless(radio_files.decoder(),"FFmpeg required")
    def test_metadata_and_duplicates(self):
        cover = self.root/"cover.png"
        cover.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))
        source=self.root/"test.mp3"
        subprocess.run([radio_files.decoder(),"-nostdin","-v","error","-f","lavfi","-i",
                        "sine=frequency=440:duration=4","-i",str(cover),"-map","0:a","-map","1:v",
                        "-c:a","libmp3lame","-c:v","copy","-id3v2_version","3",
                        "-metadata","title=Herbst","-metadata","artist=Test",str(source)],check=True,timeout=20)
        original=source.read_bytes()
        data=archive([("Musik/Herbst.mp3",original),("Kopie.MP3",original),("Notiz.txt",b"x")])
        report=inbox.receive_zip(io.BytesIO(data),len(data))
        first,second=report["results"]
        self.assertEqual(first["track"]["title"],"Herbst")
        self.assertEqual(first["track"]["artist"],"Test")
        self.assertTrue(first["track"]["cover"])
        self.assertEqual(second["error"],"Bereits vorhanden")
        self.assertEqual(report["skipped"],1)
        self.assertTrue(all("error" in r for r in inbox.receive_zip(io.BytesIO(data),len(data))["results"]))
        self.assertEqual([p.read_bytes() for p in inbox.ROOT.glob("*.mp3")],[original])
        self.assertEqual(source.read_bytes(),original)
