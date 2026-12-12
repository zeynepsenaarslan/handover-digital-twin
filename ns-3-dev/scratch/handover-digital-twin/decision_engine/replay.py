#!/usr/bin/env python3
"""Replay observed PHY reports and compare candidate decisions with native A3 starts."""

import argparse
import csv
import json
import math
from collections import defaultdict, deque
from dataclasses import asdict
from itertools import groupby
from pathlib import Path
from statistics import median

from policy import Policy, Settings

MS = 1_000_000
EVIDENCE = ["time_ns", "imsi", "bwp", "source_cell", "phase", "event", "reason", "candidate_cell",
            "serving_rsrp_dbm", "candidate_rsrp_dbm", "serving_age_ns", "candidate_age_ns",
            "margin_db", "score", "eligible_ns", "serving_load", "candidate_load"]


def rows(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def batches(path):
    previous = -1
    for stamp, group in groupby(rows(path), lambda row: int(row["time_ns"])):
        if stamp <= previous:
            raise ValueError(f"{path}: expected chronological batches")
        yield stamp, list(group)
        previous = stamp


class LoadWindow:
    """Use completed slots ending strictly before the observation barrier."""

    def __init__(self, path, slot_ns, window_ns):
        self.source = batches(path)
        self.upcoming = next(self.source, None)
        self.slot_ns = slot_ns
        self.window_ns = window_ns
        self.buffer = deque()
        self.totals = defaultdict(lambda: [0, 0])

    def advance(self, stamp):
        while self.upcoming and self.upcoming[0] + self.slot_ns < stamp:
            start, slot = self.upcoming
            increments = []
            for row in slot:
                key = int(row["bwp"]), int(row["cell"])
                used = int(row["used_prb_symbols"])
                available = int(row["available_prb_symbols"])
                totals = self.totals[key]
                totals[0] += used
                totals[1] += available
                increments.append((key, used, available))
            self.buffer.append((start, increments))
            self.upcoming = next(self.source, None)
        while self.buffer and self.buffer[0][0] < stamp - self.window_ns:
            _, increments = self.buffer.popleft()
            for key, used, available in increments:
                self.totals[key][0] -= used
                self.totals[key][1] -= available
        result = defaultdict(dict)
        for (bwp, cell), (used, available) in self.totals.items():
            if available > 0:
                result[bwp][cell] = used / available
        return result


def starts(path):
    return [(int(r["time_ns"]), int(r["imsi"]), int(r["source_cell"]), int(r["target_cell"]))
            for r in rows(path)]


def compare(predicted, native, tolerance, boundary):
    """Match same UE/source/target once, nearest timestamps first within tolerance."""
    candidates = defaultdict(list)
    for index, event in enumerate(native):
        candidates[event[1:]].append((event[0], index))
    pairs = sorted((abs(t - ref), i, j) for i, (t, *key) in enumerate(predicted)
                   for ref, j in candidates[tuple(key)] if abs(t - ref) <= tolerance)
    matched = []
    used_predicted, used_native = set(), set()
    for _, i, j in pairs:
        if i not in used_predicted and j not in used_native:
            used_predicted.add(i)
            used_native.add(j)
            matched.append((predicted[i], native[j]))
    return {
        "predicted": len(predicted), "native": len(native), "matched": len(matched),
        "predicted_evaluation": sum(e[0] >= boundary for e in predicted),
        "native_evaluation": sum(e[0] >= boundary for e in native),
        "matched_by_native_evaluation": sum(ref[0] >= boundary for _, ref in matched),
        "precision": len(matched) / len(predicted) if predicted else None,
        "recall": len(matched) / len(native) if native else None,
        "median_replay_minus_native_ms": median((p[0] - n[0]) / MS for p, n in matched)
        if matched else None,
    }, matched


def run(args):
    parameters = dict(line[2:].split("=", 1)
                      for line in (args.run / "arguments.txt").read_text().splitlines()
                      if line.startswith("--"))
    period = int(parameters["measurementMs"]) * MS
    boundary = round(float(parameters["evaluationStart"]) * 1e9)
    stop = round(float(parameters["duration"]) * 1e9)
    hysteresis = args.hysteresis if args.hysteresis is not None else (
        math.floor(float(parameters["hysteresis"]) * 2 + 0.5) / 2)
    ttt = args.ttt_ms if args.ttt_ms is not None else int(parameters["tttMs"])
    age = args.max_age_ms if args.max_age_ms is not None else period / MS
    weight = args.prb_weight if args.policy == "rsrp-prb" else 0.0
    settings = Settings(hysteresis, round(ttt * MS), 0.5 ** (args.filter_k / 4),
                        round(age * MS), weight, args.min_radio_margin)
    values = (hysteresis, ttt, age, weight, args.filter_k, args.load_window_ms,
              args.match_ms, args.min_radio_margin)
    if not all(map(math.isfinite, values)) or min(values[:-1]) < 0 or not age or (
            weight and not args.load_window_ms):
        raise ValueError("Invalid replay parameters")
    if not (args.run / "summary.csv").is_file():
        raise ValueError("Replay requires a completed run")
    loads = LoadWindow(args.run / "prb-slots.csv", MS // 2 ** int(parameters["numerology"]),
                       round(args.load_window_ms * MS)) if weight else None
    args.output.mkdir(parents=True)
    policies = {}
    predicted = []
    with (args.output / "evidence.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, EVIDENCE)
        writer.writeheader()
        def record(stamp, imsi, policy, evidence, event):
            writer.writerow(dict(time_ns=stamp, imsi=imsi, bwp=0, source_cell=policy.serving,
                                 event=event,
                                 phase="evaluation" if stamp >= boundary else "warmup", **evidence))
            if evidence["reason"] == "trigger":
                predicted.append((stamp, imsi, policy.serving, evidence["candidate_cell"]))

        def drain_timers(before):
            while True:
                due = sorted((deadline, imsi) for imsi, policy in policies.items()
                             if (deadline := policy.deadline()) is not None and deadline < before)
                if not due:
                    break
                stamp, imsi = due[0]
                policy = policies[imsi]
                # Recheck the latest sampled score. The timer receives no new observations.
                evidence = policy.evaluate(stamp, last_load)
                record(stamp, imsi, policy, evidence, "timer")

        last_load = {}
        for stamp, batch in batches(args.run / "measurements.csv"):
            if stamp >= stop:
                break
            drain_timers(stamp)
            last_load = loads.advance(stamp).get(0, {}) if loads else {}
            observations = {}
            for row in batch:
                if int(row["bwp"]) != 0:
                    continue
                imsi = int(row["imsi"])
                serving = int(row["serving_cell"])
                source, samples = observations.setdefault(imsi, (serving, {}))
                if source != serving:
                    raise ValueError(f"Conflicting serving cells at {stamp} for {imsi}")
                samples[int(row["measured_cell"])] = float(row["rsrp_dbm"] or "nan")
            for imsi, (serving, samples) in sorted(observations.items()):
                policy = policies.setdefault(imsi, Policy(settings))
                record(stamp, imsi, policy, policy.observe(stamp, serving, samples, last_load),
                       "measurement")
            drain_timers(stamp + 1)
        drain_timers(stop)
    with (args.output / "external-decisions.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("time_ns", "imsi", "target_cell"))
        writer.writerows((t, imsi, target) for t, imsi, _, target in predicted)
    native_enabled = parameters.get("handover", "1") == "1"
    native = starts(args.run / "handover-start.csv")
    native_a3 = native if native_enabled else []
    comparison, matched = compare(predicted, native_a3, round(args.match_ms * MS), boundary)
    with (args.output / "matched.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("replay_time_ns", "native_time_ns", "imsi", "source_cell", "target_cell"))
        writer.writerows((p[0], n[0], *p[1:]) for p, n in matched)
    result = {"run": str(args.run.resolve()), "policy": args.policy, "settings": asdict(settings),
              "load_window_ms": args.load_window_ms, "match_ms": args.match_ms,
              "native_a3_enabled": native_enabled, "evaluation_start_ns": boundary,
              "comparison": comparison if native_enabled else None}
    (args.output / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path, help="New output directory")
    parser.add_argument("--policy", choices=("a3", "rsrp-prb"), default="a3")
    parser.add_argument("--hysteresis", type=float)
    parser.add_argument("--ttt-ms", type=float)
    parser.add_argument("--max-age-ms", type=float)
    parser.add_argument("--filter-k", type=float, default=4)
    parser.add_argument("--prb-weight", type=float, default=10)
    parser.add_argument("--min-radio-margin", type=float, default=-3)
    parser.add_argument("--load-window-ms", type=float, default=100)
    parser.add_argument("--match-ms", type=float, default=20)
    run(parser.parse_args())


if __name__ == "__main__":
    main()
