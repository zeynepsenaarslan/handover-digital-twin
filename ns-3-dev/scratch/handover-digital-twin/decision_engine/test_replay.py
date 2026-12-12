"""Regression tests for timing, missing observations and causal load windows."""

import tempfile
import unittest
from pathlib import Path

from policy import Policy, Settings
from replay import LoadWindow, compare


class PolicyTest(unittest.TestCase):
    def test_ttt_between_reports_and_single_decision_per_epoch(self):
        policy = Policy(Settings(3, 15, 0.5, 20))
        self.assertEqual(policy.observe(0, 1, {1: -90, 2: -85}, {})["reason"], "ttt_wait")
        self.assertEqual(policy.deadline(), 15)
        self.assertEqual(policy.evaluate(15, {})["reason"], "trigger")
        self.assertEqual(policy.evaluate(16, {})["reason"], "epoch_already_emitted")
        self.assertEqual(policy.observe(17, 2, {1: -75, 2: -90}, {})["reason"], "ttt_wait")

    def test_filter_staleness_and_ttt_reset(self):
        policy = Policy(Settings(3, 15, 0.5, 10))
        policy.observe(0, 1, {1: -90, 2: -85}, {})
        second = policy.observe(5, 1, {1: -90, 2: -81}, {})
        self.assertEqual(second["candidate_rsrp_dbm"], -83)
        self.assertEqual(policy.evaluate(16, {})["reason"], "serving_measurement_missing_or_stale")
        self.assertIsNone(policy.deadline())
        third = policy.observe(17, 1, {1: -90, 2: -81}, {})
        self.assertEqual(third["candidate_rsrp_dbm"], -81)
        self.assertEqual(third["eligible_ns"], 0)

    def test_load_policy_and_radio_floor(self):
        policy = Policy(Settings(3, 0, 1, 20, 10, -3))
        samples = {1: -90, 2: -94, 3: -91}
        self.assertEqual(policy.observe(0, 1, samples, {})["reason"], "serving_load_missing")
        decision = policy.observe(1, 1, samples, {1: 1, 2: 0, 3: 0.2})
        self.assertEqual((decision["reason"], decision["candidate_cell"]), ("trigger", 3))


class ReplayTest(unittest.TestCase):
    def test_slot_completion_and_weighted_utilization(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "slots.csv"
            path.write_text("time_ns,bwp,cell,used_prb_symbols,available_prb_symbols\n"
                            "0,0,1,1,2\n10,0,1,1,8\n20,0,1,6,6\n")
            load = LoadWindow(path, slot_ns=10, window_ns=25)
            self.assertEqual(load.advance(10), {})
            self.assertEqual(load.advance(20)[0][1], 0.5)
            self.assertAlmostEqual(load.advance(21)[0][1], 0.2)
            self.assertEqual(load.advance(41)[0][1], 1.0)

    def test_matches_are_one_to_one(self):
        predicted = [(8, 1, 2, 3), (9, 1, 2, 3), (9, 1, 3, 2)]
        result, matches = compare(predicted, [(10, 1, 2, 3)], 3, 9)
        self.assertEqual(result["matched"], 1)
        self.assertEqual(matches[0][0], predicted[1])


if __name__ == "__main__":
    unittest.main()
