"""Regression checks for buffered IPC and live source-time filtering."""
import io
import unittest

from run import PublishedCsv
from state import MS, Twin
from policy import Policy, Settings


class LiveTest(unittest.TestCase):
    def test_watermark_does_not_read_future_partial_row(self):
        published = PublishedCsv(io.BytesIO(b"a,b\n1,2\n3,4\n5,"))
        self.assertEqual(published.until(8), [{"a":"1", "b":"2"}])
        self.assertEqual(published.until(12), [{"a":"3", "b":"4"}])
        with self.assertRaisesRegex(ValueError, "complete CSV prefix"):
            published.until(14)

    def test_delayed_reports_keep_ewma_and_true_age(self):
        policy = Policy(Settings(3, 0, 0.5, 20*MS))
        policy.observe(40*MS, 1, {1:-90, 2:-87}, {}, sample_times={1:20*MS, 2:20*MS})
        result = policy.observe(60*MS, 1, {1:-90, 2:-83}, {},
                                sample_times={1:40*MS, 2:40*MS})
        self.assertEqual(result["candidate_rsrp_dbm"], -85)
        self.assertEqual(result["candidate_age_ns"], 20*MS)
        self.assertEqual(result["reason"], "trigger")

    def test_no_forecast_uses_live_radio_and_pending_blocks(self):
        from state import UeState
        twin = Twin("rf-prb", None, MS//2, 3, 0)
        ue = UeState(Policy(twin.settings), serving=1, connected=True, pending=True)
        twin.ues[7] = ue
        ue.measurements = {1:(-90,20*MS), 2:(-80,20*MS)}
        self.assertEqual(twin.decide(40*MS,0)[0], [])
        ue.pending = False
        self.assertEqual(twin.decide(40*MS,0)[0], [(7,1,2)])


if __name__ == "__main__":
    unittest.main()
