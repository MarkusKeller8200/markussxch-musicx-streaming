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

    def test_restore_after_incompatible_migration(self):
        import sqlite3
        from contextlib import closing
        from unittest.mock import patch

        baseline = backup.verify(self.copy)
        self.assertEqual(baseline["version"], backup.VERSION)
        self.assertEqual(baseline["database"], backup.inspect_db(self.source/backup.DB))
        candidate = self.root/"candidate"
        backup.transfer(self.copy, candidate, restore=True)
        with closing(sqlite3.connect(candidate/backup.DB)) as db:
            db.execute("ALTER TABLE accounts RENAME TO accounts_next")
            db.execute("PRAGMA user_version=999")
            db.commit()
        with self.assertRaisesRegex(ValueError, "Portal accounts missing"):
            backup.inspect_db(candidate/backup.DB)
        with patch.object(backup, "VERSION", "incompatible"):
            with self.assertRaisesRegex(ValueError, "incompatible"):
                backup.transfer(self.copy, self.target, restore=True)
        self.assertFalse(self.target.exists())
        restored = backup.transfer(self.copy, self.target, restore=True)
        self.assertEqual(restored, baseline)
        accounts = Accounts(self.target/backup.DB)
        token = accounts.login(self.owner, self.password)
        self.assertEqual(accounts.workspace(token), {"revision":2, "values":self.values})
        self.assertEqual(self.before, {p.name:backup.digest(p) for p in self.source.iterdir()})

    def test_encrypted_offsite_restore(self):
        # Only a disposable fixture. The test key never enters the snapshot.
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            from cryptography.exceptions import InvalidTag
        except ImportError:
            self.skipTest("optional cryptography package required")
        import base64

        cipher = AESGCM(AESGCM.generate_key(bit_length=256))
        payload = json.dumps({p.name: base64.b64encode(p.read_bytes()).decode("ascii")
                              for p in self.copy.iterdir()}).encode()
        aad = b"musicx-portal-test-v1"
        nonce = secrets.token_bytes(12)
        offsite = self.root/"remote.bin"
        offsite.write_bytes(nonce + cipher.encrypt(nonce, payload, aad))
        blob = offsite.read_bytes()
        with self.assertRaises(InvalidTag):
            cipher.decrypt(blob[:12], blob[12:-1]+bytes([blob[-1]^1]), aad)
        received = json.loads(cipher.decrypt(blob[:12], blob[12:], aad))
        restored = self.root/"decrypted"
        restored.mkdir()
        for name, data in received.items():
            self.assertIn(name, backup.FILES | {"manifest.json"})
            (restored/name).write_bytes(base64.b64decode(data, validate=True))
        self.assertEqual(backup.verify(self.copy), backup.verify(restored))
        backup.transfer(restored, self.target, restore=True)
        accounts = Accounts(self.target/backup.DB)
        token = accounts.login(self.owner, self.password)
        self.assertEqual(accounts.workspace(token), {"revision": 2, "values": self.values})
        self.assertEqual(json.loads((self.target/"station.json").read_bytes()), {"name": "Pilot"})
