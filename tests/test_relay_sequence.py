import unittest
from relay_sequence import BLOCK, transition


class Sequence(unittest.TestCase):
    intro = b"\x00\x12"*24
    news = b"\x00\x20"*22
    outro = b"\x00\x30"*24

    def run_event(self, source, frames=50, stop=lambda:False):
        events = []
        result = b"".join(transition(self.intro,source,self.outro,frames,stop,events.append))
        return result,events

    def test_cut_and_return(self):
        self.assertEqual(self.run_event([self.news]*2,12),
                         (self.intro+self.news+self.news[:4]+self.outro,["completed"]))

    def test_no_announcement(self):
        for source in ([],[b""],[bytes(16)],[b"x"]):
            self.assertEqual(self.run_event(source)[0],b"")
        self.assertEqual(self.run_event([self.news],stop=lambda:True)[0],b"")
        for clip in (b"",bytes(100),self.intro):
            with self.assertRaises(ValueError):
                list(transition(self.intro,[self.news],clip,10))

    def test_once_on_failure(self):
        def faulty():
            yield self.news
            raise TimeoutError
        self.assertEqual(self.run_event(faulty()),(self.intro+self.news+self.outro,["interrupted"]))
        cancelled = iter([False,False,True])
        self.assertEqual(self.run_event([self.news],stop=lambda:next(cancelled)),
                         (self.intro+self.outro,["cancelled"]))
        data,events = self.run_event([self.news]+[bytes(BLOCK)]*30,200000)
        self.assertEqual(events,["silence"])
        self.assertTrue(data.endswith(self.outro))
