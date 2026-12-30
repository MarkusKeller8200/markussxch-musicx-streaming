from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import offline_images as images


class OfflineTest(unittest.TestCase):
    def test_transfer(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(images, "docker") as docker:
            folder = Path(tmp)/"package"
            calls = []
            def command(*args):
                calls.append(args[1])
                if args[1] == "save":
                    Path(args[3]).write_bytes(b"test archive")
                if args[1] == "inspect":
                    return "linux/amd64 sha256:" + "1"*64
                return ""
            docker.side_effect = command
            checksum = images.export(folder, "pilot")
            self.assertEqual(images.install(folder, checksum), "pilot")
            with self.assertRaises(ValueError):
                images.install(folder, "0"*64)
            (folder/"images.tar").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                images.install(folder, checksum)
            self.assertEqual(calls.count("load"), 1)

    def test_invalid_project_and_platform(self):
        with self.assertRaises(ValueError):
            images.tags("--all")
        with patch.object(images, "docker", return_value="linux/arm64 sha256:" + "2"*64):
            with self.assertRaises(ValueError):
                images.inspect("pilot-core:latest")
