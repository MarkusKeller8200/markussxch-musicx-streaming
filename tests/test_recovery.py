"""Deterministic failure tests. No network access or live service changes."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch, call

import station_node as sender


class RecoveryTest(unittest.TestCase):
    def test_repeated_failures_then_stable_source(self):
        node = SimpleNamespace(radio=SimpleNamespace(state={"next": None}))
        times = [0, 1, 6, 7, 17, 18, 38, 39, 79, 80, 140, 141, 201, 510, 515]
        with patch.object(sender, "broadcast", side_effect=[OSError()] * 7 + [KeyboardInterrupt()]), \
                patch.object(sender.time, "monotonic", side_effect=times), \
                patch.object(sender.time, "sleep") as wait, self.assertRaises(KeyboardInterrupt):
            sender.maintain_broadcast(node)
        self.assertEqual(wait.call_args_list, [call(s) for s in [5, 10, 20, 40, 60, 60, 5]])

    def test_wait_for_boundary_without_restarting(self):
        node = SimpleNamespace(radio=SimpleNamespace(state={"next": 12250}))
        with patch.object(sender, "broadcast", side_effect=KeyboardInterrupt) as connect, \
                patch.object(sender.time, "time", side_effect=[5, 10, 12.25]), \
                patch.object(sender.time, "sleep") as wait, self.assertRaises(KeyboardInterrupt):
            sender.maintain_broadcast(node)
        self.assertEqual(wait.call_args_list, [call(5), call(2.25)])
        connect.assert_called_once_with(node)
