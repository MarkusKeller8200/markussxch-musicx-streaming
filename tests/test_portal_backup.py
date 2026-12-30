import json
from pathlib import Path
import secrets
import tempfile
import unittest

import portal_backup as backup
from portal_accounts import Accounts


class RestoreTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = self.root/"portal"
        self.copy = self.root/"snapshot"
        self.target = self.root/"restored"
        self.station = self.root/"station"
        self.station.mkdir()
        (self.station/"station.json").write_text('{"name":"Pilot"}')
        self.original = self.source/"original.mp3"
        self.owner = "desk@radio.example"
        self.password = secrets.token_urlsafe(30)
        accounts = Accounts(self.source/backup.DB)
        accounts.set_password(self.owner, "user", self.password)
        token = accounts.login(self.owner, self.password)
        self.values = {"musicx.sets.v1": '[{"id":"set-a"}]', "musicx.week.v1": '[{"start":"09:00"}]'}
        for revision, (key, value) in enumerate(self.values.items()):
            accounts.workspace(token, dict(revision=revision,key=key,value=value))
        self.original.write_bytes(b"synthetic fixture")
        self.before = {p.name:backup.digest(p) for p in self.source.iterdir()}
        backup.transfer(self.source, self.copy, station=self.station)

    def test_restore_to_new_folder(self):
        self.assertEqual(backup.verify(self.copy)["database"]["workspaces"], 1)
        backup.transfer(self.copy, self.target, restore=True)
        accounts = Accounts(self.target/backup.DB)
        token = accounts.login(self.owner, self.password)
        self.assertEqual(accounts.workspace(token), {"revision":2, "values":self.values})
        self.assertEqual(json.loads((self.target/"station.json").read_bytes()), {"name":"Pilot"})
        self.assertEqual({p.name for p in self.target.iterdir()}, {backup.DB, "station.json"})
        self.assertFalse((self.copy/self.original.name).exists())
        self.assertEqual(self.before, {p.name:backup.digest(p) for p in self.source.iterdir()})
        with self.assertRaises(FileExistsError):
            backup.transfer(self.copy, self.source, restore=True)
        with self.assertRaises(FileExistsError):
            backup.transfer(self.source, self.copy)

    def test_changed_files_and_incompatible_versions(self):
        path = self.copy/"manifest.json"
        saved = json.loads(path.read_bytes())
        for key in ("version", "format"):
            path.write_text(json.dumps(dict(saved, **{key:"other"})))
            with self.assertRaises(ValueError):
                backup.transfer(self.copy, self.target, restore=True)
        path.write_text(json.dumps(saved))
        (self.copy/"station.json").write_text("{}")
        with self.assertRaises(ValueError):
            backup.transfer(self.copy, self.target, restore=True)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.before, {p.name:backup.digest(p) for p in self.source.iterdir()})

    def test_unexpected_file_rejected(self):
        (self.copy/"extra").write_text("unexpected")
        with self.assertRaises(ValueError):
            backup.verify(self.copy)
        with self.assertRaises(ValueError):
            backup.transfer(self.source, self.source/"nested")
