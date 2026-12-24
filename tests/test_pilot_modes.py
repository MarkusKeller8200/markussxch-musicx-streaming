from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import test_channel


class Modes(unittest.TestCase):
    def test_broken_adaptive_frame_reverts_once_and_accounts_for_both_attempts(self):
        with tempfile.TemporaryDirectory() as tmp, patch("dashboard.mix_policy",return_value={"mode":"swap"}), \
                patch("shadow_mix.render",side_effect=[({},b"bad"),({},bytes(16))]) as renderer:
            tracks=[dict(id=i,title=i,ms=65000) for i in ("a","b")]
            sample=Mock(side_effect=[(1,0),(1.5,12)])
            detail,audio=test_channel.prepare(*tracks,Path(tmp),sample)
            self.assertEqual([r.args[1] for r in renderer.call_args_list],["swap","classic"])
            self.assertEqual(detail["ids"],["a","b"])
            self.assertEqual((detail["cpuSeconds"],detail["peakMiB"]),(.5,12))
            self.assertTrue(detail["failed"])
            self.assertEqual(len(audio),16)

    @patch.dict("os.environ",MUSICX_STATION="MusiCX Check")
    def test_autodj_normalises_output_without_replaygain_or_analysis(self):
        import runpy
        root=Path(__file__).resolve().parents[1]/"pilot"
        choose=runpy.run_path(str(root/"next_track.py"))["choose"]
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            playlist=folder/"rotation.m3u"
            playlist.write_text("/music/a.mp3\n/music/b.mp3\n")
            for state in (None,"{"):
                if state:
                    (folder/"mix.json").write_text(state)
                self.assertIn(choose(playlist,folder/"last"),("/music/a.mp3","/music/b.mp3"))
        script=(root/"dj.liq").read_text()
        self.assertIn("mix = normalize(target=-15., gain_max=3., gain_min=-10., mix)",script)
        self.assertLess(script.index("mix = cross("),script.index("mix = normalize("))
        self.assertLess(script.index("mix = normalize("),script.index("output.icecast("))
