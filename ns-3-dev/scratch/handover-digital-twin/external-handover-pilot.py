#!/usr/bin/env python3
"""Generate and audit the open-loop handover smoke test."""

import argparse
import csv
import statistics
from pathlib import Path


def rows(directory, name):
    with (directory / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def generate(reference, output):
    connection, = rows(reference, "connections.csv")
    imsi = int(connection["imsi"])
    source = int(connection["cell"])
    cells = {int(row["cell"]) for row in rows(reference, "cells.csv")}
    target, = cells - {source}
    commands = [
        (0, imsi, target),
        (100_000_000, imsi, 65535),
        (110_000_000, imsi, source),
        (120_000_000, 0, target),
        (250_000_000, imsi, target),
        (250_000_001, imsi, target),
        (251_000_000, imsi, target),
        (400_000_000, imsi, target),
        (799_999_999, imsi, source),
    ]
    with output.open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("time_ns", "imsi", "target_cell"))
        writer.writerows(commands)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(run):
    copied = rows(run, "external-handover-decisions.csv")
    events = rows(run, "external-handover-events.csv")
    expected = [
        [("rejected", "ue_not_connected")],
        [("rejected", "unknown_target")],
        [("rejected", "already_serving")],
        [("rejected", "unknown_imsi")],
        [("applied", ""), ("started", "ue_rrc"), ("completed", "ue_rrc")],
        [("rejected", "handover_pending")],
        [("rejected", "handover_pending")],
        [("rejected", "already_serving")],
        [("applied", ""), ("unresolved_at_stop", "")],
    ]
    require(len(copied) == len(expected), "Unexpected number of copied decisions")
    for command, wanted in zip(copied, expected):
        observed = [row for row in events if row["decision_id"] == command["decision_id"]]
        require([(row["event"], row["detail"]) for row in observed] == wanted,
                f"Unexpected lifecycle for {command['decision_id']}: {observed}")
        first = observed[0]
        require(first["event_time_ns"] == command["time_ns"] and
                all(row["imsi"] == command["imsi"] and
                    row["target_cell"] == command["target_cell"] for row in observed),
                "Command provenance mismatch")
    applied, start, end = [row for row in events if row["decision_id"] == "5"]
    for event, filename, identity in [
        (start, "handover-start.csv", "source_cell"),
        (end, "handover-success.csv", "cell"),
    ]:
        assert_event, = rows(run, filename)
        require((assert_event["time_ns"], assert_event["imsi"], assert_event[identity]) ==
                (event["event_time_ns"], event["imsi"], event["trace_cell"]), filename)
    require(applied["ue_cell"] == applied["source_cell"] and
            end["ue_cell"] == end["target_cell"] and
            applied["ue_state"] == end["ue_state"] == "CONNECTED_NORMALLY",
            "Unexpected before/after RRC state")
    during, = [row for row in events if row["decision_id"] == "7"]
    require(during["ue_state"] == "CONNECTED_HANDOVER", "UE was not in handover at retry")
    boundaries = int(start["event_time_ns"]), int(end["event_time_ns"])
    packets = [row for row in rows(run, "packet-rx.csv")
               if row["imsi"] == end["imsi"] and row["duplicate"] == "0"]
    print(f"IMSI {end['imsi']}: {applied['source_cell']} -> {end['target_cell']}; "
          f"apply/start/end ns = {applied['event_time_ns']}/{boundaries[0]}/{boundaries[1]}; "
          f"durations ns = {end['since_applied_ns']} (apply), {end['since_start_ns']} (start)")
    for label, lower, upper in (
        ("before", boundaries[0] - 100_000_000, boundaries[0]),
        ("during", *boundaries),
        ("after", boundaries[1], boundaries[1] + 100_000_000),
    ):
        received = [row for row in packets if lower <= int(row["rx_time_ns"]) < upper]
        require(received or label == "during", f"No received packets {label} handover")
        delays = [int(row["delay_ns"]) / 1e6 for row in received]
        print(f"{label}: {len(received)} unique deliveries, "
              f"mean delay ms = {statistics.mean(delays) if delays else 'unobserved'}")
    print(rows(run, "qos.csv"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    creator = modes.add_parser("generate")
    creator.add_argument("reference", type=Path)
    creator.add_argument("output", type=Path)
    checker = modes.add_parser("audit")
    checker.add_argument("run", type=Path)
    args = parser.parse_args()
    if args.mode == "generate":
        generate(args.reference, args.output)
    else:
        audit(args.run)


if __name__ == "__main__":
    main()
