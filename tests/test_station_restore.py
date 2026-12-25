"""Verify the public presentation, source announcement and restored station in isolation."""
from email.message import Message
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import build_info
import player
import station_info
import station_node


class StationRestoreTest(unittest.TestCase):
    def get(self, route):
        request = Mock(path=route, headers=Message(), wfile=io.BytesIO())
        request.server.server_port = player.PORT
        request.headers["Host"] = f"127.0.0.1:{player.PORT}"
        player.Listener.do_GET(request)
        request.send_error.assert_not_called()
        return request.wfile.getvalue()

    def test_two_stations_and_restore(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, MUSICX_SOURCE="fixture-only"))
        for number, name in enumerate(("Radio Nord", "Radio Süd")):
            folder = root / str(number)
            folder.mkdir()
            os.environ["MXT_STATION_DIR"] = str(folder)
            config = dict(name=name, accent="#42bcde", operator="Testbetrieb", contact="team@example.org")
            (folder/"station.json").write_text(json.dumps(config), encoding="utf8")
            logo = (player.ROOT/"symbol.jpg").read_bytes()
            (folder/"logo.jpg").write_bytes(logo)
            self.assertEqual(station_info.logo(), logo)
            for route in ("/", "/embed"):
                page = self.get(route).decode()
                self.assertIn(name, page)
                self.assertIn('href="/info"', page)
                self.assertNotIn("Start-MusiCX", page)
            self.assertIn(name, self.get("/info").decode())
            self.assertIn(b"--cyan:#42bcde", self.get("/player.css"))
            self.assertEqual(self.get("/symbol.jpg"), logo)

            node = Mock()
            node.radio.state = {"next": None}
            with patch.object(station_node.socket, "create_connection") as connect:
                sock = connect.return_value.__enter__.return_value
                sock.makefile.return_value.__enter__.return_value.readline.return_value = b""
                with self.assertRaisesRegex(OSError, "source rejected"):
                    station_node.broadcast(node)
                announcement = sock.sendall.call_args.args[0].decode()
                self.assertIn("Ice-Name: "+name+"\r\n", announcement)

            restored = root / ("restore-"+str(number))
            shutil.copytree(folder, restored)
            os.environ["MXT_STATION_DIR"] = str(restored)
            code = ("import json, station_info as s; "
                    "print(json.dumps([s.settings(), s.broadcast_name(), bool(s.logo())]))")
            result = subprocess.check_output([sys.executable, "-c", code], cwd=build_info.ROOT, timeout=10)
            self.assertEqual(json.loads(result), [config, name, True])
            dashboard = build_info.render(build_info.read("dashboard/index.html"))
            self.assertIn("Über MusiCXtream", dashboard)
            self.assertIn('href="#admin"', dashboard)
            self.assertIn("Version "+build_info.read("VERSION"), dashboard)
