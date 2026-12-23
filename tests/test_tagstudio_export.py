import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tagstudio_export import export


class TagStudioExport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()
        self.root = self.parent / "tracks"
        self.root.mkdir()
        self.catalog = {"root": str(self.root), "tracks": []}
        self.rows = []

    def add(self, name, status, cover=False):
        p = self.root / name
        p.write_bytes(b"original")
        self.catalog["tracks"].append(dict(path=str(p), id=name, artist="TH;EN",
                                          title="=FORMEL", size=8, stamp=p.stat().st_mtime_ns))
        self.rows.append({"analysis": {"audioCheck": dict(
            status=status, coverWarning=cover, issues=["header"], deltaMs=-137)}})
        return p

    def test_playlists_and_csv(self):
        audio = self.add("Grün.mp3", "warning")
        cover = self.add("Cover.MP3", "ok", True)
        both = self.add("Beide.mp3", "unreadable", True)
        self.add("OK.mp3", "ok")
        folder, counts, skipped = export(self.catalog, self.rows, self.parent)
        self.assertEqual((counts, skipped), ({"Audio": 2, "Cover": 2}, 0))
        for category, first in [("Audio", audio), ("Cover", cover)]:
            lines = (folder / f"MusiCX-{category}.m3u8").read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines, ["#EXTM3U", str(first), str(both)])
        with (folder / "MusiCX-Befunde.csv").open(encoding="utf-8-sig") as f:
            report = list(csv.reader(f, delimiter=";"))
        self.assertEqual(len(report), 5)
        self.assertEqual(report[1][2:4], ["TH;EN", "'=FORMEL"])
        self.assertEqual(report[1][6], "-137")
        self.assertNotEqual(export(self.catalog, self.rows, self.parent)[0], folder)
        self.assertEqual(audio.read_bytes(), b"original")

    @patch("stream_probe.decoder", return_value="ffmpeg")
    @patch("tagstudio_export.subprocess.run")
    def test_optional_position(self, run, decoder):
        self.add("decoder.mp3", "warning", True)
        self.rows[0]["analysis"]["audioCheck"]["decodedMs"] = 8000
        export(self.catalog, self.rows, self.parent)
        run.assert_not_called()

        def stop(*args, stdout, **kwargs):
            stdout.write(bytes(16000))
            return unittest.mock.Mock(returncode=1, stderr=b"Header missing")

        run.side_effect = stop
        folder = export(self.catalog, self.rows, self.parent, locate=True)[0]
        run.assert_called_once()
        with (folder / "MusiCX-Befunde.csv").open(encoding="utf-8-sig") as f:
            _, audio, cover = list(csv.reader(f, delimiter=";"))
        self.assertEqual(audio[-2:], ["1000", "7000"])
        self.assertEqual(cover[-2:], ["", ""])

    @patch("tagstudio_export.first_error", return_value=None)
    def test_unknown_position_is_blank(self, probe):
        self.add("bad.mp3", "warning")
        folder = export(self.catalog, self.rows, self.parent, locate=True)[0]
        with (folder / "MusiCX-Befunde.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(list(csv.reader(f, delimiter=";"))[1][-2:], ["", ""])

    def test_changed_missing_outside_or_unchecked(self):
        self.add("changed.mp3", "warning").write_bytes(b"new")
        self.add("missing.mp3", "warning").unlink()
        self.add("../outside.mp3", "warning")
        self.add("other.wav", "warning")
        self.add("unchecked.mp3", "ok")
        self.rows[-1] = {}
        _, counts, skipped = export(self.catalog, self.rows, self.parent)
        self.assertEqual((counts, skipped), ({"Audio": 0, "Cover": 0}, 5))
