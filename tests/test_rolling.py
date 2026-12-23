import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import autodj
import dashboard
import dj_tags
import runpy
import rolling

choose = runpy.run_path(str(Path(__file__).resolve().parents[1]/"pilot"/"next_track.py"))["choose"]


def songs():
    return [dict(id=f"{i:024x}", artist=f"Band {i%20}", title=f"Song {i}",
                 genre="A", key="8A", bpm=122+i%4, ms=360000, grid=None, cues=[])
            for i in range(650)]


class RadioTests(unittest.TestCase):
    def test_horizon_and_refill(self):
        pool = songs()
        first = rolling.build(pool, [], "auto", 0, seed=7)
        self.assertGreaterEqual(rolling.duration(first), 49*rolling.HOUR)
        new = rolling.build(pool, first[1:], "auto", 356, seed=3,
                            history=[autodj.identity(first[0])], previous=first[:1])
        self.assertEqual(first[1:], new[:len(first)-1])
        self.assertNotIn(first[0]["id"], [t["id"] for t in new])
        self.assertEqual(len(set(t["id"] for t in new)),len(new))
        for i,t in enumerate(new):
            self.assertNotIn(t["artist"], [x["artist"] for x in new[max(0,i-6):i]])
            if i:
                self.assertTrue(autodj.compatible(new[i-1],t))

    def test_profile(self):
        self.assertEqual([rolling.profile_at(h,"auto") for h in (1,2,8,9,17,18)],
                         ["club","soft","soft","day","day","club"])
        plan = rolling.build(songs(), [], "club", 0, hours=1)
        switched = rolling.build(songs(), plan[:4], "soft", 0, hours=1)
        self.assertEqual(switched[:4],plan[:4])
        self.assertEqual(switched[4]["profile"],"soft")
        with self.assertRaises(ValueError):
            rolling.build([], [], "auto", 0)

    def test_playlist_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/"list"
            cursor = Path(tmp)/"cursor"
            file.write_text("/music/1.mp3\n/music/2.mp3\n")
            self.assertEqual(choose(file,cursor),"/music/1.mp3")
            file.write_text("/music/1.mp3\n/music/3.mp3\n")
            self.assertEqual(choose(file,cursor),"/music/3.mp3")
            self.assertEqual(choose(file,cursor),"/music/1.mp3")
            file.write_text("/music/../a.mp3")
            with self.assertRaises(ValueError):
                choose(file,cursor)

    def test_grid_and_cues(self):
        data = b"\1\1"+base64.b64encode(b"\1\1CUE\0\0\0\0\6\0\0\0\0\3\xe8")
        frames = [("GEOB",b"\0mime\0\0Serato Markers2\0"+data,0),
                  ("TXXX",b"\3TAGSTUDIO_BEATGRID\0bpm=124; first=0.25; conf=0.8",0)]
        with patch("music_library.frames",return_value=frames):
            meta = dj_tags.read(Path(__file__),5000)
        self.assertEqual(meta["grid"]["first"],0.25)
        self.assertEqual(meta["cues"],[1000])
        self.assertEqual(dj_tags.cues(b"bad"),[])

    def test_radio_snapshot(self):
        plan = dict(mode="auto",tracks=songs()[:20])
        source = dict(server_name="MusiCX Radio",title="Band 3 - Song 3",listenurl=dashboard.MOUNT)
        with patch("rolling.load",return_value=plan):
            data = dashboard.snapshot({"icestats":{"source":source}})
        self.assertEqual(data["radio"]["index"],3)
        self.assertEqual(data["rotation"]["count"],16)
        self.assertEqual(data["queue"],plan["tracks"][4:7])
