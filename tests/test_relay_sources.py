import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import relay_sources


class Sources(unittest.TestCase):
    def test_off_by_default(self):
        with patch.dict(os.environ,MXT_RELAY_FILE=""):
            self.assertEqual(relay_sources.approved(),[])

    def test_catalog(self):
        source = dict(name="Studio",url="https://news.radio.example/live.mp3",until="2031-12-31")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"relay.json"
            with patch.dict(os.environ,MXT_RELAY_FILE=str(path)):
                path.write_text(json.dumps([source]))
                self.assertEqual(relay_sources.approved(),[source])
                for url in ["http://news.radio.example/","https://localhost","https://127.0.0.1/",
                            "https://user@news.radio.example","https://news.radio.example/?id=123",
                            "https://host.internal","https://news.radio.example/#address"]:
                    path.write_text(json.dumps([dict(source,url=url)]))
                    with self.assertRaises(ValueError):
                        relay_sources.approved()
                for entries in [[source,source],[dict(source,until="")],[dict(source,name="")],{}]:
                    path.write_text(json.dumps(entries))
                    with self.assertRaises(ValueError):
                        relay_sources.approved()
