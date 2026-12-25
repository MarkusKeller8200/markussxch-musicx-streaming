"""Specification model only. The model never connects or changes a live source."""
import unittest


class Endpoint:
    """A single authority at the shared mount. No client-side leader election."""
    def __init__(self):
        self.owner = None
        self.available = True
        self.uncertain = False
        self.generation = 0

    def select(self, source, *, valid_plan, expected_generation, manual=False):
        if (not self.available or self.generation != expected_generation or
                source not in ("primary", "standby") or not valid_plan or
                self.owner is not None or (self.uncertain and not manual)):
            return False
        self.owner = source
        self.uncertain = False
        self.generation += 1
        return True

    def disconnect(self, source, generation):
        if not self.available or source != self.owner or generation != self.generation:
            return False
        self.owner = None
        self.generation += 1
        return True


class StandbyScenario(unittest.TestCase):
    def setUp(self):
        self.mount = Endpoint()
        self.assertTrue(self.mount.select("primary", valid_plan=True, expected_generation=0))

    def test_confirmed_loss_and_controlled_return(self):
        m = self.mount
        self.assertTrue(m.disconnect("primary", 1))
        self.assertFalse(m.select("standby", valid_plan=False, expected_generation=2))
        self.assertTrue(m.select("standby", valid_plan=True, expected_generation=2))
        self.assertFalse(m.select("primary", valid_plan=True, expected_generation=3))
        self.assertTrue(m.disconnect("standby", 3))
        self.assertTrue(m.select("primary", valid_plan=True, expected_generation=4))
        self.assertFalse(m.disconnect("primary", 1))
        self.assertEqual(m.owner, "primary")

    def test_network_partition_then_maintenance(self):
        m = self.mount
        m.uncertain = True
        self.assertFalse(m.select("standby", valid_plan=True, expected_generation=1, manual=True))
        self.assertTrue(m.disconnect("primary", 1))
        self.assertFalse(m.select("standby", valid_plan=True, expected_generation=2))
        self.assertTrue(m.select("standby", valid_plan=True, expected_generation=2, manual=True))

    def test_endpoint_failure_prevents_takeover(self):
        m = self.mount
        m.available = False
        self.assertFalse(m.disconnect("primary", 1))
        self.assertFalse(m.select("standby", valid_plan=True, expected_generation=1, manual=True))
