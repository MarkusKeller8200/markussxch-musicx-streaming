import unittest

import sync_audit as audit


class SyncAuditTest(unittest.TestCase):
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
