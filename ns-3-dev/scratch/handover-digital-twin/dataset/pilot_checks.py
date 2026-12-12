"""Summarize the initial attachment and handover boundary of a completed pilot."""

import argparse
import csv
import json
from pathlib import Path
from collections import Counter, defaultdict


def events(run, name):
    with (run / f"{name}.csv").open(newline="") as stream:
        return [(int(row["time_ns"]), int(row["imsi"])) for row in csv.DictReader(stream)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    options = dict(line.split("=", 1) for line in
                   (args.run / "arguments.txt").read_text().splitlines())
    boundary = round(float(options["--evaluationStart"]) * 1e9)
    connections = {}
    for time, imsi in sorted(events(args.run, "connections")):
        connections.setdefault(imsi, time)
    active = set()
    handovers = [(time, kind, imsi) for kind, name in enumerate(
        ("handover-start", "handover-success", "handover-error"))
        for time, imsi in events(args.run, name)]
    early = [0, 0, 0]
    late = [0, 0, 0]
    for time, kind, imsi in sorted(handovers):
        if time < boundary:
            early[kind] += 1
            if kind == 0:
                active.add(imsi)
            else:
                active.discard(imsi)
        else:
            late[kind] += 1
    attached = sum(time < boundary for time in connections.values())
    report = {"boundary_ns": boundary, "expected_ues": int(options["--ues"]),
              "attached_before_boundary": attached,
              "latest_initial_attachment_ns": max(connections.values(), default=None),
              "early_start_ok_error": early, "evaluation_start_ok_error": late,
              "last_early_handover_start_ns": max(
                  (t for t, kind, _ in handovers if kind == 0 and t < boundary), default=None),
              "last_early_handover_success_ns": max(
                  (t for t, kind, _ in handovers if kind == 1 and t < boundary), default=None),
              "ue_pending_at_boundary": sorted(active)}
    load = defaultdict(lambda: [0, 0])
    with (args.run / "prb-slots.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if int(row["time_ns"]) >= boundary:
                totals = load[int(row["cell"])]
                totals[0] += int(row["used_prb_symbols"])
                totals[1] += int(row["available_prb_symbols"])
    report["evaluation_cell_prb"] = {cell: used / capacity
                                     for cell, (used, capacity) in sorted(load.items()) if capacity}
    conditions = args.run / "los-state.csv"
    if conditions.exists():
        with conditions.open(newline="") as stream:
            report["evaluation_los_counts"] = Counter(
                row["condition"] for row in csv.DictReader(stream) if int(row["time_ns"]) >= boundary)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
