#!/usr/bin/env python3
"""Validate the stationary append-only initial association experiments."""

import argparse
from collections import defaultdict
import csv
import math
from pathlib import Path


def read(path):
    """Return the contents of one simulation CSV."""
    with path.open(newline="") as source:
        return list(csv.DictReader(source))


def verify_audit(directory):
    """Check cell-order independence and the raw power scaling in the two-cell probe."""
    rows = read(directory / "initial-audit.csv")
    scores = {(int(r["first_cell_tx_dbm"]), r["legacy"], r["reversed"], int(r["cell"])):
              float(r["score_db"]) for r in rows if r["score_db"]}
    first, second = sorted({k[-1] for k in scores})
    for power in (30, 40):
        for cell in (first, second):
            assert math.isclose(scores[power, "0", "0", cell], scores[power, "0", "1", cell],
                                abs_tol=1e-10)
    delta = scores[40, "0", "0", first] - scores[30, "0", "0", first]
    assert math.isclose(delta, 10 + 10 * math.log10(40 / 30), abs_tol=1e-10)
    assert scores[40, "0", "0", second] == scores[30, "0", "0", second]
    assert scores[30, "1", "0", first] != scores[30, "1", "1", first]
    assert all((power, "0", order, first) not in scores
               for power in (0, -5) for order in ("0", "1"))
    native_choice = max((first, second), key=lambda cell: scores[30, "1", "0", cell])
    connection = read(directory / "connections.csv")[0]
    assert int(connection["cell"]) == native_choice
    print(f"Audit: raw 30→40 dBm = {delta:.6f} dB; corrected = "
          f"{delta - 10 * math.log10(40 / 30):.6f} dB; native attach cell {native_choice}")


def verify_pair(base, sectors):
    """Check both attachment arms and count handovers by their start time."""
    candidates, routes = [], []
    for policy in ("matched-closest", "score"):
        directory = base / f"{sectors}-{policy}"
        rows = read(directory / "initial-candidates.csv")
        grouped = defaultdict(list)
        for row in rows:
            assert math.isclose(float(row["selection_score_db"]),
                                float(row["reference_score_db"]) + float(row["tx_dbm"]) - 30,
                                abs_tol=1e-10)
            grouped[row["imsi"]].append(row)
        assert len(grouped) == 50 and all(len(x) == 7 * sectors for x in grouped.values())
        selected = {}
        different = 0
        for imsi, cells in grouped.items():
            nearest = min(cells, key=lambda row: float(row["distance_m"]))
            strongest = max(cells, key=lambda row: float(row["selection_score_db"]))
            assert nearest["closest"] == "1" and strongest["strongest"] == "1"
            chosen, = [row for row in cells if row["selected"] == "1"]
            assert chosen == (strongest if policy == "score" else nearest)
            selected[imsi] = chosen["cell"]
            different += nearest["cell"] != strongest["cell"]
        first_connections = {}
        for row in read(directory / "connections.csv"):
            first_connections.setdefault(row["imsi"], row["cell"])
        assert first_connections == selected

        candidates.append([{key: val for key, val in row.items() if key != "selected"}
                           for row in rows])
        coordinates = {}
        for row in read(directory / "grid.csv"):
            key = row["imsi"], row["time_ns"]
            coordinates[key] = [float(row[k]) for k in ("x_m", "y_m", "z_m", "speed_mps")]
        routes.append(coordinates)

        starts = read(directory / "handover-start.csv")
        successes = read(directory / "handover-success.csv")
        errors = read(directory / "handover-error.csv")
        stationary = sum(int(row["time_ns"]) < 600_000_000 for row in starts)
        print(f"{7 * sectors} cells {policy}: {different} differing candidates; "
              f"stationary/moving starts {stationary}/{len(starts) - stationary}, "
              f"{len(successes)} successes, {len(errors)} errors")
    assert candidates[0] == candidates[1]
    assert routes[0].keys() == routes[1].keys()
    for key in routes[0]:
        assert all(math.isclose(a, b, abs_tol=1e-7)
                   for a, b in zip(routes[0][key], routes[1][key]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    if args.audit:
        verify_audit(args.audit)
    for sector_count in (1, 3):
        verify_pair(args.base, sector_count)
