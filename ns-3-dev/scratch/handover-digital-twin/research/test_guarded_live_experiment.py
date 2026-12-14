"""Focused tests for guarded live command handling."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from guarded_live_experiment import GuardedTwin, MS


class GuardedTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.twin = GuardedTwin("rf-prb", None, MS, 3, 256 * MS)
        self.twin.output = Path(self.temporary.name)
        self.twin.quantile = 5.0
        self.ue = SimpleNamespace(serving=1, measurements={1: (-90, 980*MS), 2: (-85, 980*MS)},
                                  predictions={2: -7.0}, loads={1: .6, 2: .2},
                                  policy=SimpleNamespace(emitted=True))
        self.twin.ues = {1: self.ue}

    def call(self):
        with patch("guarded_live_experiment.Twin.decide", return_value=(
                [(1, 1, 2)], {1: {"reason": "trigger", "candidate_cell": 2}})):
            return self.twin.decide(1000*MS, 0)

    def test_negative_upper_bound_defers_and_unlocks(self):
        commands, reasons = self.call()
        self.assertEqual(commands, [])
        self.assertEqual(reasons[1]["reason"], "defer_forecast")
        self.assertFalse(self.ue.policy.emitted)
        self.assertEqual(self.ue.predictions[2], -7)

    def test_weak_serving_bypasses_veto(self):
        self.ue.measurements[1] = (-100, 980*MS)
        commands, _ = self.call()
        self.assertEqual(commands, [(1, 1, 2)])

    def test_missing_forecast_falls_back(self):
        self.ue.predictions.clear()
        commands, _ = self.call()
        self.assertEqual(commands, [(1, 1, 2)])

    def test_recent_reverse_is_deferred(self):
        self.ue.predictions.clear()
        self.twin.previous_serving[1] = 2
        commands, reasons = self.call()
        self.assertEqual(commands, [])
        self.assertEqual(reasons[1]["reason"], "defer_reversal")


if __name__ == "__main__":
    unittest.main()
