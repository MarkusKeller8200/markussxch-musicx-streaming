import base64
import json
from pathlib import Path
import secrets
import tempfile
import time
import unittest
from unittest.mock import patch

import setup_station as setup
from portal_accounts import Accounts, totp


class StationSetup(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.root/"music").mkdir()
        (self.root/"music"/"one.mp3").write_bytes(b"fixture")
        (self.root/"emergency").mkdir()
        (self.root/"emergency"/"backup.mp3").write_bytes(b"fixture")
        self.config = self.root/".env.standalone"

    def run_setup(self, *answers):
        inputs = iter(answers)
        return setup.configure(self.root, lambda _: next(inputs))

    def test_resume_and_lock(self):
        with self.assertRaises(StopIteration):
            self.run_setup("en", "pilot")
        self.assertFalse(self.config.exists())
        self.assertTrue(self.run_setup("", "", "", "256", "path", "yes"))
        original = self.config.read_bytes()
        self.assertIn(b"MXT_STATION=pilot", original)
        self.assertIn(b"MXT_BITRATE=256", original)
        self.assertIn(b"MXT_AUTODJ=path", original)
        self.assertFalse((self.root/".env.setup-draft").exists())
        with self.assertRaises(FileExistsError):
            self.run_setup()
        self.assertEqual(self.config.read_bytes(), original)

    def test_invalid_paths_space_and_cancel(self):
        for path in ("../music", "./foo\nMXT_ADMIN=x", "/"):
            with self.assertRaises(ValueError):
                self.run_setup("de", "local", path)
        with patch.object(setup.shutil, "disk_usage") as storage:
            storage.return_value.free = 1
            with self.assertRaises(ValueError):
                self.run_setup("de", "local", "./music")
        self.assertFalse(self.run_setup("", "", "", "", "", "nein"))
        self.assertFalse(self.config.exists())
        (self.root/"emergency"/"backup.mp3").write_bytes(b"")
        with self.assertRaises(ValueError):
            self.run_setup("", "", "")

    def test_first_admin_requires_code_and_cannot_replace_accounts(self):
        db = self.root/"pilot"/"accounts.sqlite3"
        codes = self.root/"codes.json"
        operator = "operator@radio.example"
        key = secrets.token_bytes(20)
        codes.write_text(json.dumps({operator:base64.b32encode(key).decode()}))
        password = secrets.token_urlsafe(24)
        with self.assertRaises(ValueError):
            setup.first_admin(db, codes, operator, password, "")
        self.assertFalse(db.exists())
        code = totp(key, int(time.time())//30)
        setup.first_admin(db, codes, operator, password, code)
        self.assertEqual(Accounts(db).lookup(operator)[0], "admin")
        with self.assertRaises(FileExistsError):
            setup.first_admin(db, codes, operator, password, code)

    def test_rotation_and_bitrate(self):
        import publish_plan
        import station_node
        with patch.dict("os.environ", MXT_AUTODJ="path", MXT_BITRATE="320"):
            pool = {k: ({"id": k}, {"bpm": v}, None) for k, v in enumerate([110, 160, 111])}
            self.assertEqual([x["id"] for x in publish_plan.arrange(pool)], [0, 1, 2])
            self.assertEqual(station_node.output_rate(), "320")
        with patch.dict("os.environ", MXT_AUTODJ="wrong", MXT_BITRATE="0"):
            with self.assertRaises(ValueError):
                publish_plan.arrange({})
            with self.assertRaises(ValueError):
                station_node.output_rate()
