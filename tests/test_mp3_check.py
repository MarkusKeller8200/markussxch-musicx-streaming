import tempfile
import unittest
from pathlib import Path

import mp3_check


def size(n):
    return bytes((n >> shift) & 127 for shift in (21, 14, 7, 0))


def sample(version, extra=b"", copies=1):
    frames = bytearray()
    for key, data in [(b"TPE1", b"Artist"), (b"TBPM", b"120"), (b"TKEY", b"8A")] + [
            (b"TXXX", b"TAGSTUDIO_BEATGRID\0bpm=120; first=0.5; conf=0.9" + extra)] * copies:
        n = len(data) + 1
        frames.extend(key + (size(n) if version == 4 else n.to_bytes(4, "big"))
                      + bytes(3) + data)
    return b"ID3" + bytes([version, 0, 0]) + size(len(frames)) + frames + AUDIO


AUDIO = (b"\xff\xfb\x90\x00" + bytes(413)) * 1300


class UploadTest(unittest.TestCase):
    def test_quality_grades_and_short_upload(self):
        import io
        import mp3_import as inbox
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder, patch.object(inbox,"ROOT",Path(folder)):
            with self.assertRaises(ValueError):
                inbox.receive(io.BytesIO(b"ID3"), 100)
            self.assertEqual(list(Path(folder).iterdir()),[])
            data=sample(4)
            title=b"TIT2"+size(6)+bytes(3)+b"Track"
            body=title+data[10:-len(AUDIO)]
            path=Path(folder)/"test.mp3"
            path.write_bytes(data[:6]+size(len(body))+body+AUDIO)
            self.assertEqual(inbox.inspect_mp3(path)["check"]["grade"],"yellow")
            with patch("dj_tags.read",return_value=dict(grid={"source":"TagStudioSX"},cues=[13000],outro_ms=13000)):
                self.assertEqual(inbox.inspect_mp3(path)["check"]["grade"],"green")
            path.write_bytes(path.read_bytes().replace(b"120",b"999"))
            self.assertIn("bpm",inbox.inspect_mp3(path)["check"]["missing"])

    def test_portable(self):
        for version in (3, 4):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as folder:
                a = Path(folder) / "title.mp3"
                b = Path(folder) / "alone" / "renamed.mp3"
                b.parent.mkdir()
                data = sample(version)
                a.write_bytes(data)
                b.write_bytes(data)
                result = mp3_check.check(b)
                self.assertEqual(result, mp3_check.check(a))
                self.assertEqual(result["missing_or_unreadable"], ["title", "outro"])
                self.assertEqual(result["grid_source"], "TagStudioSX")
                self.assertIsNone(result["confirmed_downbeat"])
                self.assertEqual(b.read_bytes(), data)
                self.assertEqual(list(b.parent.iterdir()), [b])

    def test_embedded_in_renamed_mp3(self):
        import bar_plan
        import dj_tags
        import mp3_import
        import subprocess
        import sys
        import json
        from unittest.mock import patch
        prefix = b"; downbeat_v=1; meter=4/4; confirmed_shift="
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "renamed.mp3"
            for version, shift in [(3, 0), (4, 3)]:
                data = sample(version, prefix + str(shift).encode())
                original = root / "original.mp3"
                original.write_bytes(data)
                original.rename(path)
                result = subprocess.check_output([sys.executable, "-B", str(Path(mp3_check.__file__).resolve()),
                                                  path.name], cwd=root)
                self.assertEqual(json.loads(result)["confirmed_downbeat"], shift)
                track = mp3_import.inspect_mp3(path)
                self.assertEqual(track["check"]["downbeat"], shift)
                tag = dj_tags.read(path, track["ms"])["grid"]
                x = dict(studio=tag, bpm=120, seconds=180, intro=12, outro=168, tail=180, sound=0,
                         breaks=[], **{k:dict(phase=0, quality=.8) for k in ("in", "out")})
                t = dict(id="song", ms=180000, cues=[], outro_ms=162500)
                with patch("smartmix.decision", return_value=({"beats":16, "end":160, "start":1}, "")):
                    row = bar_plan.propose(t, t, x, x, None)
                    self.assertEqual(row["confirmed_offsets"], [shift, shift])
                    row = bar_plan.propose(t, t, x, x, None, confirmed=lambda *_: 1)
                    self.assertEqual(row["confirmed_offsets"], [1, 1])
                self.assertEqual(path.read_bytes(), data)
                self.assertEqual(list(root.iterdir()), [path])
                path.unlink()
            for extra, copies in [(prefix+b"4",1), (prefix+b"0",2), (prefix+b"1; confirmed_shift=2",1),
                                  (b"; confirmed_shift=0",1), (prefix.replace(b"4/4",b"3/4")+b"0",1),
                                  (prefix.replace(b"v=1",b"v=2")+b"0",1)]:
                path.write_bytes(sample(4, extra, copies))
                self.assertIsNone(mp3_check.check(path)["confirmed_downbeat"])

    def test_missing_and_truncated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "untagged.mp3"
            path.write_bytes(b"ID3" + bytes([4, 0, 0]) + size(0) + AUDIO)
            self.assertEqual(mp3_check.check(path)["missing_or_unreadable"],
                             ["title", "artist", "bpm", "key", "beatgrid", "outro"])
            for data in (AUDIO, b"ID3"):
                path.write_bytes(data)
                with self.assertRaisesRegex(ValueError, "ID3 version"):
                    mp3_check.check(path)
