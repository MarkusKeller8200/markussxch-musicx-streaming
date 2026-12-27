from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from music_library import read_track
from radio_files import decoder
from relay_clips import decode, prepare
from relay_dispatch import WavClips


class LibraryClips(unittest.TestCase):
    @unittest.skipUnless(decoder(),"requires local ffmpeg")
    def test_local_mp3_conversion(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            root = folder/"music"
            root.mkdir()
            tracks = []
            original = []
            for hz in (820,1540):
                path = root/(str(hz)+".mp3")
                subprocess.run([decoder(),"-v","error","-f","lavfi","-i",
                                f"sine=frequency={hz}:duration=1","-ar","44100",str(path)],
                               timeout=10,check=True)
                original.append(path.read_bytes())
                tracks.append(read_track(path))
            row = dict(mode="relay",intro=dict(id=tracks[0]["id"],ms=1000),
                       outro=dict(id=tracks[1]["id"],ms=1000))
            out = folder/"clips"
            with patch("relay_clips.music_library.load",return_value=dict(root=str(root),tracks=tracks)):
                prepare([row],out)
            self.assertNotEqual(row["intro"],row["outro"])
            for i,field in enumerate(("intro","outro")):
                self.assertEqual(len(WavClips(out)[row[field]["id"]]),44100*4)
                self.assertEqual(Path(tracks[i]["path"]).read_bytes(),original[i])
            with self.assertRaises(ValueError):
                decode(tracks[0],out)
            with self.assertRaises(ValueError):
                decode(dict(tracks[0],stamp=0),root)
