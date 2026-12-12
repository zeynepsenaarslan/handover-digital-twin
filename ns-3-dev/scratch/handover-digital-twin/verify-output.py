#!/usr/bin/env python3
"""Check the CSV contract of a completed Handover Digital Twin run."""

import argparse
import csv
import math
import sqlite3
from contextlib import closing
from tempfile import TemporaryDirectory
from pathlib import Path

from dataset.phy_index import DiskMeasurements


def rows(path):
    """Yield records while checking CSV column alignment."""
    with path.open(newline="") as source:
        for row in csv.DictReader(source):
            if None in row or None in row.values():
                raise ValueError(f"Misaligned CSV at {path}: {row}")
            yield row


def require(condition, message):
    """Raise a readable error if a run violates the CSV contract."""
    if not condition:
        raise ValueError(message)


def verify_quality(directory, options, cells, connected, flows):
    """Cross-check new quality files against radio limits and application counters."""
    if not (directory / "dl-sinr.csv").exists():
        return
    end = round(float(options["duration"]) * 1e9)
    time_step = 1_000_000 >> int(options["numerology"])
    slot_keys = set()
    for row in rows(directory / "prb-slots.csv"):
        time = int(row["time_ns"])
        key = (time, row["cell"], row["bwp"])
        require(key not in slot_keys and int(row["cell"]) in cells, f"PRB slot identity: {key}")
        require(time % time_step == 0 and 0 <= time < end, f"PRB slot timing: {key}")
        slot_keys.add(key)
        used, capacity = int(row["used_prb_symbols"]), int(row["available_prb_symbols"])
        require(capacity == int(row["available_prbs"]) * int(row["available_symbols"]),
                f"PRB denominator: {key}")
        if capacity:
            require(0 <= used <= capacity and
                    math.isclose(float(row["utilization"]), used / capacity, abs_tol=1e-10),
                    f"PRB utilization: {key}")
        else:
            require(not row["utilization"], f"Undefined PRB utilization: {key}")
    expected_slots = ((end + time_step - 1) // time_step) * len(cells)
    require(0 < len(slot_keys) <= expected_slots, "Unexpected count of traced cell slots")

    sinr_count = 0
    for row in rows(directory / "dl-sinr.csv"):
        require(row["imsi"] in connected and int(row["serving_cell"]) in cells, "SINR identity")
        power = row["sinr_linear"]
        if power and float(power) > 0:
            require(math.isclose(float(row["sinr_db"]), 10 * math.log10(float(power)),
                                 abs_tol=1e-8), "Incorrect SINR dB conversion")
        else:
            require(not row["sinr_db"], "Undefined SINR dB conversion")
        sinr_count += 1

    packets = {}
    for row in rows(directory / "packet-rx.csv"):
        key = (row["imsi"], row["direction"])
        tx, rx = int(row["tx_time_ns"]), int(row["rx_time_ns"])
        require(0 <= tx <= rx < end and rx - tx == int(row["delay_ns"]), "Invalid packet delay")
        require(int(row["bytes"]) == int(options["packetSize"]), "Wrong UDP datagram size")
        sequences = packets.setdefault(key, {})
        require((row["sequence"] in sequences) == (row["duplicate"] == "1"), "Duplicate sequence")
        sequences.setdefault(row["sequence"], row)

    traffic = {(r["imsi"], r["direction"]): r for r in flows}
    qos_keys = set()
    for row in rows(directory / "qos.csv"):
        key = (row["imsi"], row["direction"])
        require(key not in qos_keys and key in traffic, f"QoS flow identity: {key}")
        qos_keys.add(key)
        sent = int(row["tx_packets"])
        source = traffic[key]
        require(sent * int(options["packetSize"]) == int(source["tx_bytes"]), "Accepted sends")
        received = list(packets.get(key, {}).values())
        require(len(received) == int(row["unique_rx_packets"]), "Unique reception count")
        require(sent - len(received) == int(row["undelivered_packets"]), "Undelivered count")
        if sent:
            require(math.isclose(float(row["undelivered_ratio"]), (sent - len(received)) / sent,
                                 abs_tol=1e-10), "Undelivered ratio")
        else:
            require(not row["undelivered_ratio"], "Undefined undelivered ratio")
        duration = (int(row["window_end_ns"]) - int(row["window_start_ns"])) / 1e9
        require(math.isclose(float(row["rx_throughput_bps"]),
                             8 * sum(int(r["bytes"]) for r in received) / duration),
                "Incorrect application throughput")
        if received:
            require(math.isclose(float(row["mean_delay_ns"]),
                                 sum(int(r["delay_ns"]) for r in received) / len(received)),
                    "Mean delay disagrees with reception events")
        else:
            require(not row["mean_delay_ns"], "Undefined delay")
    require(qos_keys == traffic.keys(), "Missing QoS flow aggregates")
    print(f"{directory.name}: {sinr_count} SINR samples, {len(slot_keys)}/{expected_slots} cell/slot samples")


def verify_handovers(directory, options):
    """Verify pairing and reverse transitions independently from the C++ recorder."""
    if not (directory / "handover-duration.csv").exists():
        return
    events = []
    for file, kind in (("handover-start.csv", 0), ("handover-error.csv", 1),
                       ("handover-success.csv", 2)):
        events.extend((int(row["time_ns"]), kind, row) for row in rows(directory / file))
    pending, previous = {}, {}
    expected_durations, expected_ping = [], []
    threshold = int(options["pingPongMs"]) * 1_000_000
    for time, kind, row in sorted(events, key=lambda event: (event[0], event[1])):
        imsi = row["imsi"]
        if kind == 0:
            pending[imsi] = (row["source_cell"], row["target_cell"], time)
            continue
        start = pending.pop(imsi, None)
        if kind == 1 or start is None or row["cell"] != start[1]:
            previous.pop(imsi, None)
            continue
        source, target, start_time = start
        expected_durations.append((imsi, source, target, start_time, time, time - start_time))
        if imsi in previous:
            old_source, old_target, old_time = previous[imsi]
            if threshold and (old_source, old_target) == (target, source) and time - old_time <= threshold:
                expected_ping.append((imsi, target, source, old_time, time, time - old_time))
        previous[imsi] = (source, target, time)
    for name, expected in (("handover-duration.csv", expected_durations),
                           ("ping-pong.csv", expected_ping)):
        actual = [tuple(row.values()) for row in rows(directory / name)]
        require(sorted(actual) == sorted(tuple(map(str, values)) for values in expected),
                f"Unexpected events in {name}")
    print(f"{directory.name}: {len(expected_durations)} paired handovers, "
          f"{len(expected_ping)} ping-pongs")


def verify(directory, measured=None):
    """Validate radio event provenance, topology, mobility and run counters."""
    options = dict(
        line.removeprefix("--").split("=", 1)
        for line in (directory / "arguments.txt").read_text().splitlines()
    )
    summary, = rows(directory / "summary.csv")
    cells = {
        int(row["cell"]): (float(row["x_m"]), float(row["y_m"]))
        for row in rows(directory / "cells.csv")
    }
    require(len(cells) == int(options["sites"]) * int(options["sectors"]), "Wrong cell count")

    if measured is None:
        measured = {}
    serving_count = 0
    for row in rows(directory / "measurements.csv"):
        time = int(row["time_ns"])
        cell = int(row["measured_cell"])
        key = (row["imsi"], row["measured_cell"], row["bwp"], time)
        require(time % (1_000_000 * int(options["measurementMs"])) == 0, f"PHY window: {key}")
        require(cell in cells, f"Unknown measured cell: {key}")
        serving = int(row["is_serving"])
        require(serving == (row["serving_cell"] == row["measured_cell"]), f"Serving flag: {key}")
        require(math.isfinite(float(row["rsrp_dbm"])), f"Invalid RSRP: {key}")
        require(math.isfinite(float(row["rsrq_db"])), f"Invalid RSRQ: {key}")
        if isinstance(measured, DiskMeasurements):
            measured.add(key, row)
        else:
            require(key not in measured, f"Duplicate PHY measurement: {key}")
            measured[key] = row
        serving_count += serving

    neighbors = len(measured) - serving_count
    require(len(measured) == int(summary["measurements"]), "Wrong measurement count")
    require(neighbors == int(summary["neighbor_measurements"]), "Wrong neighbor count")
    grid_seen = {}
    grid_count = 0
    moving = set()
    interval = 1_000_000 * int(options["gridMs"])
    end = round(float(options["duration"]) * 1e9)
    for row in rows(directory / "grid.csv"):
        time = int(row["time_ns"])
        triple = (row["imsi"], row["measured_cell"], row["bwp"])
        require(time % interval == 0 and 0 < time < end, f"Grid cadence: {triple}")
        speed = float(row["speed_mps"])
        require(
            (abs(speed) <= 1e-5 if time < round(float(options.get("stationarySeconds", 0)) * 1e9)
             else float(options["minSpeed"]) - 1e-5 <= speed <= float(options["maxSpeed"]) + 1e-5),
            f"Speed outside configuration: {triple} at {time}",
        )
        if speed > 0:
            moving.add(row["imsi"])
        x, y = float(row["x_m"]), float(row["y_m"])
        require(
            min(math.hypot(x - gx, y - gy) for gx, gy in cells.values())
            >= float(options["minDistance"]) - 1e-7,
            f"UE closer than configured horizontal limit: {triple}",
        )
        if row["has_report"] == "1":
            report_time = int(row["report_time_ns"])
            require(time - report_time == int(row["age_ns"]) >= 0, f"Invalid report age: {triple}")
            actual = measured.get((*triple, report_time))
            require(actual is not None, f"No source PHY report: {triple} at {report_time}")
            for field in ("rsrp_dbm", "rsrq_db"):
                require(row[field] == actual[field], f"Grid changed source {field}: {triple}")
            require(
                row["serving_at_report"] == actual["serving_cell"], f"Report serving cell: {triple}"
            )
            require(int(row["new_report"]) == (grid_seen.get(triple) != report_time),
                    f"Incorrect freshness flag: {triple}")
            grid_seen[triple] = report_time
        else:
            require(
                row["has_report"] == "0" and row["new_report"] == "0"
                and all(not row[key] for key in (
                    "report_time_ns", "age_ns", "rsrp_dbm", "rsrq_db", "serving_at_report"
                )),
                f"Missing report with populated fields: {triple}",
            )
        grid_count += 1

    expected_rows = ((end - 1) // interval) * int(options["ues"]) * len(cells)
    require(grid_count == expected_rows, "Incomplete regular grid")
    connected = {row["imsi"] for row in rows(directory / "connections.csv")}
    require(len(connected) == int(summary["connected_ues"]), "Wrong connected UE count")

    starts = {}
    for row in rows(directory / "handover-start.csv"):
        starts.setdefault(row["imsi"], []).append((int(row["time_ns"]), row["target_cell"]))
    require(sum(map(len, starts.values())) == int(summary["ho_start"]), "Wrong handover start count")
    for file, count in (("handover-success.csv", "ho_success"), ("handover-error.csv", "ho_error")):
        events = list(rows(directory / file))
        require(len(events) == int(summary[count]), f"Wrong {file} count")
        for event in events:
            candidates = [target for t, target in starts.get(event["imsi"], [])
                          if t <= int(event["time_ns"])]
            require(candidates, f"{file} has no preceding handover start")
            if count == "ho_success":
                require(candidates[-1] == event["cell"], "Handover completed on wrong target")

    flows = list(rows(directory / "traffic.csv"))
    require(len(flows) == int(summary["flows"]), "Wrong count of UDP flows")
    receiving = sum(int(row["rx_bytes"]) > 0 for row in flows)
    require(receiving == int(summary["receiving_flows"]), "Wrong count of receiving UDP flows")
    require(all(0 <= int(row["rx_bytes"]) <= int(row["tx_bytes"]) for row in flows),
            "Inconsistent application byte counters")
    verify_quality(directory, options, cells, connected, flows)
    verify_handovers(directory, options)
    print(f"{directory.name}: {len(connected)} connected, {len(moving)} moving, "
          f"{receiving}/{len(flows)} receiving flows, {len(measured)} PHY reports, "
          f"{neighbors} neighbor reports, {grid_count} grid rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path)
    parser.add_argument("--disk-index", action="store_true",
                        help="Store the exact PHY index in temporary SQLite")
    args = parser.parse_args()
    for run in args.directories:
        if args.disk_index:
            with TemporaryDirectory(prefix="hdt-verify-") as temp:
                with closing(sqlite3.connect(Path(temp) / "phy.db")) as connection:
                    verify(run, DiskMeasurements(connection))
        else:
            verify(run)
