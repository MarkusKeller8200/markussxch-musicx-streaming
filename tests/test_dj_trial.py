import math
import unittest

from ci_live import verify


class ListenerTest(unittest.TestCase):
    def audio(self, *tones):
        return [round(4000*math.sin(2*math.pi*hz*i/8000)) for hz in tones for i in range(8000)]

    def test_sequence(self):
        result = verify(self.audio(440,970,440,1250,660))
        self.assertEqual(len(result),5)

    def test_missing_return_or_silence(self):
        for tones in [(440,970,1250,660),(440,970,660,1250,0),(0,970,440,1250,660)]:
            with self.assertRaises(AssertionError):
                verify(self.audio(*tones))
