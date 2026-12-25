import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import station_info as info


class StationTest(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, MXT_STATION_DIR=root))
        self.path = Path(root) / "station.json"

    def test_bad_configuration_has_local_fallback(self):
        for invalid in (b"[]", b"{", b"x"*65537):
            self.path.write_bytes(invalid)
            self.assertIn("Angabe offen", info.page().decode())
        self.assertIsNone(info.logo())

    def test_public_fields_are_escaped_and_isolated(self):
        for name in ("Test A", "Test B"):
            self.path.write_text(json.dumps(dict(name=name, contact="<img src=x>", internal="hidden-field",
                                                 accent="#00abcd", secondary="url(https://invalid.example)")))
            self.assertEqual(info.broadcast_name(), name)
            page = info.page().decode()
            self.assertIn(name, page)
            self.assertIn("&lt;img", page)
            self.assertNotIn("hidden-field", page)
            self.assertNotIn("<img", page)
            self.assertEqual(info.colors(info.settings()), b":root{--cyan:#00abcd;}")
        for invalid in ("A\r\nInjected", "MusiCX Smart", "A"*49):
            self.path.write_text(json.dumps(dict(name=invalid)))
            self.assertEqual(info.broadcast_name(), "MusiCXtream")
        self.path.write_text("{}")
        self.assertNotIn("Test B", info.page().decode())
