"""Guard against future leakage and changing the target pair after handover."""

import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from build import generate
from train import load


def write(path, header, data):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header.split(","))
        writer.writerows(data)


class DatasetTest(unittest.TestCase):
    def test_future_mutation_changes_targets_only(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp)
            (run / "arguments.txt").write_text("--duration=0.2\n--evaluationStart=0.04\n"
                                               "--measurementMs=20\n--numerology=1\n")
            write(run / "grid.csv",
                  "time_ns,imsi,bwp,measured_cell,serving_cell,has_report,report_time_ns,"
                  "age_ns,rsrp_dbm,rsrq_db,vx_mps,vy_mps,speed_mps",
                  [(stamp, 1, 0, cell, 1, 1, stamp-20_000_000, 20_000_000, power,
                    -20, 3, 4, 5) for stamp in (40_000_000, 60_000_000)
                   for cell, power in ((1, -85), (2, -90), (3, -94))])
            write(run / "prb-slots.csv",
                  "time_ns,bwp,cell,used_prb_symbols,available_prb_symbols",
                  [(0, 0, 1, 2, 4), (0, 0, 2, 1, 4), (40_000_000, 0, 2, 4, 4)])
            profile = ((1, -85), (2, -90), (3, -94))

            def collect(future_power):
                write(run / "measurements.csv",
                      "time_ns,imsi,bwp,measured_cell,serving_cell,rsrp_dbm,rsrq_db",
                      [(stamp, 1, 0, cell, 1, power, -20) for stamp in (20_000_000, 40_000_000)
                       for cell, power in profile] + [(140_000_000, 1, 0, cell, 3, power, -20)
                                                     for cell, power in ((1, -90), (2, future_power),
                                                                         (3, -65))])
                result = list(generate(run, "run", "reference", "test", Counter(), 2))
                return result[0], result[2]

            original, following = collect(-70)
            updated, _ = collect(-60)
            self.assertEqual(original["target_100"], 20)
            self.assertEqual(updated["target_100"], 30)
            self.assertEqual(original["serving_cell"], 1)
            self.assertEqual(original["candidate_cell"], 2)
            self.assertEqual(original["candidate_prb"], 0.25)
            self.assertIsNone(original["delta_lag_20"])
            self.assertEqual(following["delta_lag_20"], -5)
            self.assertEqual({k: v for k, v in original.items() if not k.startswith("target_")},
                             {k: v for k, v in updated.items() if not k.startswith("target_")})

    def test_training_requires_independent_splits(self):
        with self.assertRaisesRegex(ValueError, "Independent"):
            load([])


if __name__ == "__main__":
    unittest.main()
