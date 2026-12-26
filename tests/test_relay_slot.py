import unittest
from relay_slot import slot
from relay_sequence import BLOCK

class Slot(unittest.TestCase):
    intro = b"\x00\x12"*(BLOCK//2)
    news = b"\x00\x22"*(BLOCK//2)
    outro = b"\x00\x32"*(BLOCK//2)

    def setUp(self):
        self.now = 0
        self.events = []
        self.busy = False
        self.allowed = True

    def advance(self, seconds):
        self.now += seconds

    def play(self, source, live=False):
        return slot(1,1.2,self.intro,source,self.outro,approved=lambda:self.allowed,
                    busy=lambda:self.busy,report=self.events.append,
                    clock=lambda:self.now,sleep=self.advance,live=live)

    def test_automatic_cue_and_cut(self):
        stream = self.play([self.news]*3)
        self.assertEqual(next(stream),self.intro)
        self.assertAlmostEqual(self.now,.9)
        self.assertEqual(list(stream),[self.news,self.news,self.outro])
        self.assertEqual(self.events,["completed"])

    def test_skip_without_contact(self):
        def fail():
            self.fail("unexpected source read")
            yield
        self.busy = True
        self.assertFalse(list(self.play(fail())))
        self.busy,self.allowed = False,False
        self.assertFalse(list(self.play(fail())))
        self.allowed,self.now = True,2
        self.assertFalse(list(self.play(fail())))
        self.assertEqual(self.events,["studio_busy","not_approved","missed"])

    def test_slow_first_block_and_midstream_deadline(self):
        def slow():
            self.advance(.28)
            yield self.news
        self.assertFalse(list(self.play(slow())))
        self.assertEqual(self.events,["missed"])
        self.now = 0
        stream = self.play([self.news]*5)
        self.assertEqual(next(stream),self.intro)
        self.assertEqual(next(stream),self.news)
        self.advance(1)
        self.assertEqual(list(stream),[self.outro])
        self.assertEqual(self.events[-1],"deadline")

    def test_revoked_after_intro(self):
        stream = self.play([self.news])
        self.assertEqual(next(stream),self.intro)
        self.allowed = False
        self.assertEqual(list(stream),[self.outro])
        self.assertEqual(self.events,["revoked"])

    def test_discards_stale_intro_audio(self):
        from threading import Event
        from ci_relay import latest
        resume,finished = Event(),Event()
        def feed():
            yield b"preflight"
            if resume.wait(2):
                yield from range(1,41)
            finished.set()
        source = latest(feed())
        self.assertEqual(next(source),b"preflight")
        resume.set()
        self.assertTrue(finished.wait(2))
        self.assertEqual(list(source),[39,40])

    def test_live_preflight_is_never_broadcast(self):
        check = b"\x00\x44"*(BLOCK//2)
        self.assertEqual(list(self.play([check,self.news],live=True)),
                         [self.intro,self.news,self.outro])
        self.assertEqual(self.events,["interrupted"])
