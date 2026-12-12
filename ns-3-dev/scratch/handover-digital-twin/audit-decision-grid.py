#!/usr/bin/env python3
"""Audit causal grid provenance and exact future RSRP pairs without exporting training rows."""

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
from itertools import groupby
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from dataset.phy_index import DiskMeasurements


def read(path):
    """Yield dictionaries from a CSV."""
    with path.open(newline="") as file:
        yield from csv.DictReader(file)


def audit(directory, raw=None):
    """Audit one run with serving and candidate IDs fixed at each grid time."""
    args = dict(line.split("=", 1) for line in (directory / "arguments.txt").read_text().splitlines())
    cutoff = round(float(args.get("--evaluationStart", args.get("--stationarySeconds", "0"))) * 1e9)
    stop = round(float(args["--duration"]) * 1e9)
    if raw is None:
        raw = {}
    for row in read(directory / "measurements.csv"):
        key = (row["imsi"], row["measured_cell"], row["bwp"], int(row["time_ns"]))
        if isinstance(raw, DiskMeasurements):
            raw.add(key, row)
        else:
            if key in raw:
                raise ValueError(f"Duplicate PHY key: {key}")
            raw[key] = {field: row[field] for field in ("rsrp_dbm", "rsrq_db")}
    ages = Counter()
    missing = matched = total = 0
    horizons = (100, 200, 500)
    coverage = {h: Counter(exact=0, missing=0, censored=0) for h in horizons}
    grid = read(directory / "grid.csv")
    for t, batch in groupby(grid, lambda row: int(row["time_ns"])):
        if t < cutoff:
            continue
        decisions = defaultdict(list)
        for row in batch:
            key = row["imsi"], row["bwp"]
            records = decisions[key]
            if row["has_report"] != "1":
                missing += 1
                continue
            observed = int(row["report_time_ns"])
            age = int(row["age_ns"])
            raw_key = (key[0], row["measured_cell"], key[1], observed)
            actual = raw.get(raw_key)
            if t - observed != age or age < 0 or actual is None or any(
                    actual[field] != row[field] for field in ("rsrp_dbm", "rsrq_db")):
                raise ValueError(f"Invalid grid provenance: {key} / {raw_key}")
            ages[age] += 1
            records.append((row["serving_cell"], row["measured_cell"], float(row["rsrp_dbm"])))
        total += len(decisions)
        for (imsi, bwp), records in decisions.items():
            if not any(source == cell for source, cell, _ in records):
                continue
            neighbors = [(power, -int(cell), cell) for source, cell, power in records if source != cell]
            if not neighbors:
                continue
            matched += 1
            source = records[0][0]
            candidate = max(neighbors)[2]
            for h, counts in coverage.items():
                at = t + h * 1_000_000
                if at >= stop:
                    counts["censored"] += 1
                elif all(raw.get((imsi, cell, bwp, at)) is not None for cell in (source, candidate)):
                    counts["exact"] += 1
                else:
                    counts["missing"] += 1
    return {"evaluation_start_ns": cutoff, "grid_decisions": total,
            "with_pair": matched, "missing_grid_rows": missing,
            "age_ns_counts": dict(sorted(ages.items())), "horizons_ms": coverage}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--disk-index", action="store_true",
                        help="Store the exact PHY index in temporary SQLite")
    args = parser.parse_args()
    reports = {}
    for run in args.runs:
        if args.disk_index:
            with TemporaryDirectory(prefix="hdt-audit-") as folder:
                with closing(sqlite3.connect(Path(folder) / "phy.db")) as connection:
                    reports[str(run)] = audit(run, DiskMeasurements(connection))
        else:
            reports[str(run)] = audit(run)
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
