import array
import math
import unittest
from unittest.mock import Mock

from ci_core_link import check_audio, trial


class CoreLink(unittest.TestCase):
    def test_only_disposable_project(self):
        compose = Mock()
        with self.assertRaises(ValueError):
            trial("musicxtream-standalone",compose,None)
        compose.assert_not_called()

    def test_signal_requires_duration_and_both_titles(self):
        def tone(hz):
            return array.array("h",(int(3000*math.sin(2*math.pi*hz*i/8000)) for i in range(8000))).tobytes()
        a,b = tone(440),tone(660)
        check_audio(a*20+b*20)
        for failed in (a*40,b*40,a+b,a*20+bytes(16000)+b*20):
            with self.assertRaises(RuntimeError):
                check_audio(failed)
