"""Compare paired delayed-control runs with explicit route tolerance checks."""
import argparse
import csv
from itertools import zip_longest
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt


def trajectory(run):
    with (run / "grid.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["measured_cell"] == "1":
                yield row


def configuration(run):
    return dict(line.removeprefix("--").split("=", 1)
                for line in (run / "arguments.txt").read_text().splitlines() if "=" in line)


def check_routes(first, second):
    max_position, max_speed, samples = 0.0, 0.0, 0
    for left, right in zip_longest(trajectory(first), trajectory(second)):
        if left is None or right is None or any(left[k] != right[k] for k in ("time_ns", "imsi")):
            raise ValueError("Trajectory keys or lengths differ")
        for key in ("x_m", "y_m", "z_m"):
            max_position = max(max_position, abs(float(left[key])-float(right[key])))
        for key in ("vx_mps", "vy_mps", "vz_mps"):
            max_speed = max(max_speed, abs(float(left[key])-float(right[key])))
        samples += 1
    if max_position > 1e-6 or max_speed > 1e-6:
        raise ValueError("Trajectory difference exceeds 1 micrometre or 1 micrometre per second")
    return {"samples": samples, "max_position_difference_m": max_position,
            "max_velocity_difference_mps": max_speed,
            "tolerance_m": 1e-6, "tolerance_mps": 1e-6}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a3", type=Path)
    parser.add_argument("guard", type=Path)
    parser.add_argument("a3_audit", type=Path)
    parser.add_argument("guard_audit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rf-prb", type=Path)
    parser.add_argument("--rf-prb-audit", type=Path)
    args = parser.parse_args()
    if bool(args.rf_prb) != bool(args.rf_prb_audit):
        parser.error("RF+PRB run and audit must be provided together")
    args.output.mkdir()
    configs = [configuration(args.a3), configuration(args.guard)]
    if args.rf_prb:
        configs.append(configuration(args.rf_prb))
    keys = ("sites", "sectors", "ues", "seed", "minSpeed", "maxSpeed", "duration",
            "twinDelayMs", "tddPattern", "measurementMs", "gridMs", "trafficStart",
            "packetIntervalMs", "packetSize", "condition", "gnbRows", "gnbColumns")
    if any(any(config.get(k) != configs[0].get(k) for k in keys) for config in configs[1:]):
        raise ValueError("Matched experiment settings differ")
    delay_ms = int(configs[0]["twinDelayMs"])
    route = check_routes(args.a3, args.guard)
    a3 = json.loads(args.a3_audit.read_text())
    guard = json.loads(args.guard_audit.read_text())
    rf = json.loads(args.rf_prb_audit.read_text()) if args.rf_prb else None
    rf_route = check_routes(args.a3, args.rf_prb) if rf else None
    for key in ("evaluation_start_s", "stop_s"):
        if a3[key] != guard[key] or (rf and a3[key] != rf[key]):
            raise ValueError("Evaluation windows do not match")
    fields = ("completed_handover", "ping_pong", "goodput_mbps", "packet_delay_p95_ms")
    labels = ("Tamamlanan handover", "Ping-pong sayısı", "Goodput (Mbit/s)",
              "Paket gecikmesi p95 (ms)")
    fig, axes = plt.subplots(2, 2, figsize=(8.4, 6), layout="constrained")
    for axis, field, label in zip(axes.flat, fields, labels):
        names = ["A3", "RF+PRB", "Deneysel"] if rf else ["A3", "Deneysel"]
        values = [a3[field], rf[field], guard[field]] if rf else [a3[field], guard[field]]
        colors = ["#17365d", "#7392b1", "#d9792b"] if rf else ["#17365d", "#d9792b"]
        bars = axis.bar(names, values, color=colors)
        axis.bar_label(bars, fmt="%.1f", padding=2)
        axis.set_ylabel(label)
        axis.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"{delay_ms} ms kontrollü uygulama gecikmesi · {a3['stop_s']:g} s pilot")
    fig.savefig(args.output / f"karsilastirma-{delay_ms}ms.svg")
    fig.savefig(args.output / f"karsilastirma-{delay_ms}ms.png", dpi=300)
    fig_qos, axes_qos = plt.subplots(2, 2, figsize=(8.4, 6), layout="constrained")
    for axis, field, label, scale in zip(
            axes_qos.flat,
            ("packet_delay_mean_ms", "whole_run_delivery_ratio", "prb_symbol_allocation_ratio", "peak_rss_kib"),
            ("Ortalama paket gecikmesi (ms)", "Bitişte teslim oranı (%)",
             "PRB-sembol tahsisi (%)", "Simülatör tepe RSS (MiB)"),
            (1, 100, 100, 1/1024)):
        values = [a3[field], rf[field], guard[field]] if rf else [a3[field], guard[field]]
        bars = axis.bar(names, [value*scale for value in values], color=colors)
        axis.bar_label(bars, fmt="%.1f", padding=2)
        axis.set_ylabel(label)
        axis.spines[["top", "right"]].set_visible(False)
    fig_qos.suptitle(f"{delay_ms} ms gecikme · QoS ve kaynak ölçümleri")
    fig_qos.savefig(args.output / f"qos-kaynak-{delay_ms}ms.svg")
    fig_qos.savefig(args.output / f"qos-kaynak-{delay_ms}ms.png", dpi=300)
    with (args.output / "comparison.json").open("x") as stream:
        json.dump({"route_validation": route, "rf_prb_route_validation": rf_route,
                   "a3": a3, "rf_prb": rf, "guarded": guard,
                   "ping_pong_denominator": "completed handovers within evaluation window"},
                  stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
