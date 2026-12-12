#!/usr/bin/env python3
"""Summarize measured pilot loads, antenna observations and label availability."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import median

NS_PER_S = 1_000_000_000


def rows(directory, name):
    """Yield rows of an experiment CSV."""
    with (directory / f"{name}.csv").open(newline="") as source:
        yield from csv.DictReader(source)


def config(directory):
    """Read the run's effective command-line options."""
    return dict(line[2:].split("=", 1)
                for line in (directory / "arguments.txt").read_text().splitlines())


def slot_load(directory, cutoff):
    """Calculate pooled and per-cell usage across observed post-warm-up slots."""
    cells = defaultdict(lambda: [0, 0])
    for row in rows(directory, "prb-slots"):
        if int(row["time_ns"]) >= cutoff:
            item = cells[row["cell"]]
            item[0] += int(row["used_prb_symbols"])
            item[1] += int(row["available_prb_symbols"])
    available = sum(capacity for _, capacity in cells.values())
    return {
        "pooled_pct": 100 * sum(used for used, _ in cells.values()) / available if available else None,
        "cells_pct": {cell: 100 * used / capacity if capacity else None
                      for cell, (used, capacity) in cells.items()},
    }


def measurement_availability(directory, cutoff, end):
    """Count exact future PHY pairs without writing training rows or implying labels."""
    observations = defaultdict(dict)
    for row in rows(directory, "measurements"):
        time = int(row["time_ns"])
        if time >= cutoff:
            key = (row["imsi"], row["bwp"], time)
            observations[key][row["measured_cell"]] = (float(row["rsrp_dbm"]),
                                                       row["is_serving"] == "1")
    anchors = []
    for (imsi, bwp, time), cells in observations.items():
        serving = [cell for cell, (_, active) in cells.items() if active]
        neighbors = [(power, int(cell), cell) for cell, (power, active) in cells.items() if not active]
        if len(serving) == 1 and neighbors:
            anchors.append((imsi, bwp, time, serving[0], max(neighbors)[2]))
    result = {}
    for horizon in (100, 200, 500):
        eligible = exact = 0
        for imsi, bwp, time, serving, neighbor in anchors:
            target_time = time + horizon * 1_000_000
            if target_time < end:
                eligible += 1
                future = observations.get((imsi, bwp, target_time), {})
                exact += serving in future and neighbor in future
        result[horizon] = {"anchors": len(anchors), "before_stop": eligible, "exact_pairs": exact}
    return result


def summarize(directory, targets=False):
    """Produce a compact summary with clearly scoped extrapolation inputs."""
    args = config(directory)
    summary, = rows(directory, "summary")
    end = float(args["duration"])
    cutoff = round(float(args.get("evaluationStart", args.get("stationarySeconds", 0))) * NS_PER_S)
    files = {file.name: file.stat().st_size for file in directory.glob("*.csv")}
    served_rsrp, served_rsrq, neighbor_rsrp, dl_sinr = [], [], [], []
    for row in rows(directory, "measurements"):
        if int(row["time_ns"]) < cutoff:
            continue
        if row["is_serving"] == "1":
            served_rsrp.append(float(row["rsrp_dbm"]))
            served_rsrq.append(float(row["rsrq_db"]))
        else:
            neighbor_rsrp.append(float(row["rsrp_dbm"]))
    for row in rows(directory, "dl-sinr"):
        if row["sinr_db"] and int(row["time_ns"]) >= cutoff:
            dl_sinr.append(float(row["sinr_db"]))
    traffic = list(rows(directory, "traffic"))
    tx = sum(int(row["tx_bytes"]) for row in traffic)
    rx = sum(int(row["rx_bytes"]) for row in traffic)
    nominal_dl = sum(float(row["nominal_bps"]) for row in rows(directory, "traffic-demand")
                     if row["direction"] == "dl") if "traffic-demand.csv" in files else None
    starts = [int(row["time_ns"]) for row in rows(directory, "handover-start")]
    output = {
        "seconds": float(summary["wall_seconds"]),
        "rss_mib": int(summary["peak_rss_kib"]) / 1024,
        "measurements": int(summary["measurements"]),
        "connected": int(summary["connected_ues"]),
        "rx_flows": int(summary["receiving_flows"]),
        "accepted_tx_bytes": tx,
        "rx_bytes": rx,
        "end_delivery_pct": 100 * rx / tx if tx else None,
        "nominal_dl_bps": nominal_dl,
        "handover_starts": int(summary["ho_start"]),
        "warmup_handover_starts": sum(time < cutoff for time in starts),
        "evaluation_handover_starts": sum(time >= cutoff for time in starts),
        "files": files,
        "grid_rows": sum(1 for _ in rows(directory, "grid")),
        "load": slot_load(directory, cutoff),
        "serving_rsrp_dbm": median(served_rsrp) if served_rsrp else None,
        "serving_rsrq_db": median(served_rsrq) if served_rsrq else None,
        "neighbor_rsrp_dbm": median(neighbor_rsrp) if neighbor_rsrp else None,
        "sinr_db": median(dl_sinr) if dl_sinr else None,
        "sinr_samples": len(dl_sinr),
        "est_30_wall_s": 30 * float(summary["wall_seconds"]) / end,
        "est_30_csv_bytes": 30 * sum(files.values()) / end,
    }
    if targets:
        output["targets"] = measurement_availability(directory, cutoff, round(end * NS_PER_S))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="+")
    parser.add_argument("--targets", action="store_true")
    args = parser.parse_args()
    print(json.dumps({d.name: summarize(d, args.targets) for d in args.directory}, indent=2))
