import unittest

import sync_audit as audit


class SyncAuditTest(unittest.TestCase):
    def test_half_beat_uses_local_grid_across_wrapped_phases_and_trim(self):
        from unittest.mock import patch
        period = 60/124
        analysis = {"out":{"phase":.125, "quality":.47}, "bpm":124}
        def check(values):
            with patch.object(audit, "phase_at", side_effect=values):
                return audit.grid_profile([],analysis,"out",.125+800*period,32*period,300)
        profile = check([0,.236,-.236,.235,None])
        self.assertEqual(profile["offsets_ms"], [0,236,-236,235,None])
        self.assertTrue(profile["half_beat"])
        self.assertFalse(check([0,.236,0,0,0])["half_beat"])
        self.assertIsNone(check([None,.236,None,.236,None])["half_beat"])
        self.assertEqual(audit.assess(dict(before_ms=[1]*3,after_ms=[1]*3,grid_b=profile)),"check_grid")
        analysis["out"]["quality"]=.1
        self.assertIsNone(check([.236]*5)["half_beat"])

    def test_profile_keeps_original_points_and_flags_quarter_beats(self):
        from unittest.mock import patch
        row = dict(a=[], b=[], render=[], skip=0, out=20, fade=8, local=False, estimated=False)
        pair = dict(start=0, end=28, fade=8)
        for value, location, screening in [(61, "interior", "check_sync"),
                                           (None, "uncertain", "uncertain"),
                                           (-60, "within_60_ms", "listen")]:
            with patch.object(audit, "offsets", side_effect=[[2, 2, 2], [1, value, 0, 0, 1]]):
                item = audit.compare(row, pair, {"bpm": 120}, {"bpm": 121})
            self.assertEqual(item["after_ms"], [1, 0, 1])
            self.assertEqual(item["deviation_location"], location)
            self.assertEqual(audit.assess(item), screening)
        self.assertEqual(audit.deviation_location([-120, 5, 2, 0, 100]), "edges_only")

    def test_matching_pairs_balanced_both_directions(self):
        tracks = [dict(id=x) for x in "abcdef"]
        cache = {x["id"]:dict(bpm=bpm) for x,bpm in zip(tracks,[120,120,121,122,121,120])}
        pairs = {audit.smartmix.media(a):dict(beats=8,next=audit.smartmix.media(b))
                 for a,b in zip(tracks,tracks[1:])}
        pairs["/music/b.mp3"]["next"] = "/music/a.mp3"
        self.assertEqual([r[0] for r in audit.candidates(tracks,cache,pairs,1)], [3,4])
        self.assertEqual([r[0] for r in audit.candidates(tracks,cache,pairs,1,1)], [5])

    def test_phase_is_measured_from_audio(self):
        def pulse(shift):
            return [500 if (i-shift)%50<5 else 10 for i in range(1800)]
        self.assertEqual(audit.offsets(pulse(0),pulse(4),120,120,2,2,8),[40]*3)
        self.assertEqual(audit.offsets(pulse(0),[0]*1800,120,120,2,2,8),[None]*3)

    def test_summary_requires_all_six_points(self):
        rows = [dict(before_ms=[10,-90,0],after_ms=[10,-20,0]),
                dict(before_ms=[10,40,0],after_ms=[10,0,70]),
                dict(before_ms=[100,None,0],after_ms=[0,0,0]),dict(error="unavailable")]
        self.assertEqual(audit.summary(rows),dict(total=4,comparable=2,uncertain=2,
                         median_peak_before_ms=65,median_peak_after_ms=45,improved=1,worse=1,over_60_ms=1,
                         screening={"check_grid":1,"check_sync":1,"uncertain":2}))
        self.assertEqual(audit.summary([]),dict(total=0,comparable=0,uncertain=0,screening={}))

    def test_screening_never_clears_a_suspect_grid_or_worse_result(self):
        def result(before, after):
            return audit.assess(dict(before_ms=[before,0,0], after_ms=[after,0,0]))
        self.assertEqual(result(-61,5),"check_grid")
        self.assertEqual(result(60,-25),"listen")
        self.assertEqual(result(33,40),"check_sync")
        self.assertEqual(result(None,0),"uncertain")
