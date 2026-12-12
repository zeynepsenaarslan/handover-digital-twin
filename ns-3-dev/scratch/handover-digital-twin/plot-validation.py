#!/usr/bin/env python3
"""Plot topology, radio traces and PHY window comparisons using existing CSV files."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def records(directory, file):
    """Read a simulation CSV without altering the original file."""
    with (directory / file).open(newline="") as source:
        yield from csv.DictReader(source)


def save(fig, output, name):
    """Export one figure for inspection and one vector version for publication."""
    for extension in ("png", "pdf"):
        fig.savefig(output / f"{name}.{extension}", dpi=170, bbox_inches="tight")
    plt.close(fig)


def position_at(route, times, time):
    """Interpolate an event position from the neighboring grid samples."""
    right = bisect_left(times, time)
    if right < len(times) and times[right] == time:
        return route[times[right]]
    if 0 < right < len(times):
        left_time, right_time = times[right - 1], times[right]
        fraction = (time - left_time) / (right_time - left_time)
        return tuple(a + fraction * (b - a)
                     for a, b in zip(route[left_time], route[right_time]))
    return None


def topology(baseline, routes, starts, successes, output):
    """Draw all UE trajectories, site locations and matched event positions."""
    fig, ax = plt.subplots(figsize=(9, 8), layout="constrained")
    for index, route in enumerate(routes.values()):
        ax.plot(*zip(*route.values()), color="#57728e", lw=0.9, alpha=0.45,
                label="UE rotası" if index == 0 else None)
    cells = list(records(baseline, "cells.csv"))
    ax.scatter([float(r["x_m"]) for r in cells], [float(r["y_m"]) for r in cells],
               marker="^", color="#172940", s=130, zorder=4, label="gNB")
    for cell in cells:
        ax.annotate(cell["cell"], (float(cell["x_m"]), float(cell["y_m"])),
                    xytext=(7, 5), textcoords="offset points", fontsize=9, weight="bold")
    times = {imsi: list(route) for imsi, route in routes.items()}
    for events, marker, color, label in (
        (starts, "o", "#b33d27", "Handover başlangıcı"),
        (successes, "+", "#007475", "Handover tamamlanması"),
    ):
        points = []
        for event in events:
            imsi = event["imsi"]
            if imsi in routes:
                point = position_at(routes[imsi], times[imsi], int(event["time_ns"]))
                if point is not None:
                    points.append(point)
        if points:
            ax.scatter(*zip(*points), marker=marker, color=color, s=33, alpha=0.8, label=label)
    ax.set(title="UMi saha yerleşimi, UE rotaları ve handover konumları",
           xlabel="x (m)", ylabel="y (m)", aspect="equal")
    ax.legend(loc="upper right")
    save(fig, output, "topology")


def rsrp_series(measurements, starts, successes, requested, output):
    """Plot raw per-cell values and highlight the serving samples and handover events."""
    ranking = Counter(row["imsi"] for row in starts)
    measured_users = sorted({r["imsi"] for r in measurements}, key=int)
    users = requested or [imsi for imsi, _ in ranking.most_common(3)] or measured_users[:3]
    if not users or any(user not in measured_users for user in users):
        raise ValueError("Seçilen IMSI için PHY ölçümü bulunamadı.")
    fig, axes = plt.subplots(len(users), 1, sharex=True, figsize=(12, 3.2 * len(users)),
                             layout="constrained", squeeze=False)
    for ax, imsi in zip(axes[:, 0], users):
        by_cell = defaultdict(list)
        serving = []
        for row in measurements:
            if row["imsi"] != imsi:
                continue
            time = int(row["time_ns"]) / 1e9
            power = float(row["rsrp_dbm"])
            by_cell[row["measured_cell"]].append((time, power))
            if row["is_serving"] == "1":
                serving.append((time, power))
        for cell, samples in sorted(by_cell.items(), key=lambda pair: int(pair[0])):
            ax.plot(*zip(*samples), lw=0.9, marker=".", ms=2, alpha=0.75, label=f"Hücre {cell}")
        if serving:
            ax.scatter(*zip(*serving), facecolors="none", edgecolors="black",
                       s=27, zorder=5, label="Serving örneği")
        for events, style, marker, height, color, label in (
            (starts, "-", "v", .98, "#b33d27", "Başlangıç"),
            (successes, "--", "o", .91, "#007475", "Tamamlanma"),
        ):
            first = True
            for event in events:
                if event["imsi"] == imsi:
                    time = int(event["time_ns"]) / 1e9
                    ax.axvline(time, ls=style, lw=1.1, color=color, alpha=.7)
                    ax.plot(time, height, marker=marker, color=color, ms=4, linestyle="none",
                            transform=ax.get_xaxis_transform(), label=label if first else None)
                    first = False
        ax.set(ylabel="RSRP (dBm)", title=f"IMSI {imsi}")
        ax.legend(ncol=5, fontsize=7, loc="lower right")
    axes[-1, 0].set_xlabel("Simülasyon zamanı (s)")
    save(fig, output, "rsrp-time")
    return users


def ecdf(ax, data, label):
    """Plot an empirical cumulative distribution from finite observations."""
    values = np.sort([value for value in data if math.isfinite(value)])
    if len(values):
        ax.step(values, np.arange(1, len(values) + 1) / len(values),
                where="post", label=f"{label} (n={len(values):,})")


def distributions(measurements, speeds, ages, output):
    """Plot RSRQ, speed and recorded report-age distributions."""
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), layout="constrained")
    for flag, label in (("1", "Serving"), ("0", "Neighbor")):
        ecdf(axes[0], [float(r["rsrq_db"]) for r in measurements if r["is_serving"] == flag], label)
    axes[0].set(xlabel="RSRQ (dB)", ylabel="Ampirik birikimli oran")
    ecdf(axes[1], speeds, "UE × zaman")
    axes[1].set_xlabel("Hız (m/s)")
    ecdf(axes[2], ages, "Raporu bulunan satırlar")
    axes[2].set_xlabel("Ölçüm yaşı (ms)")
    for ax in axes:
        ax.legend(fontsize=8)
    save(fig, output, "distributions")


def compare(directory, output):
    """Compare measurement volume, freshness, report ages and runtime."""
    windows = [20, 50, 200]
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
    metrics, fresh, no_report = [], [], []
    for ms in windows:
        run = directory / f"window-{ms}"
        summary, = records(run, "summary.csv")
        metrics.append(summary)
        grid = list(records(run, "grid.csv"))
        fresh.append(100 * sum(r["new_report"] == "1" for r in grid) / len(grid))
        no_report.append(100 * sum(r["has_report"] == "0" for r in grid) / len(grid))
        ecdf(axes[1, 0], [int(r["age_ns"]) / 1e6 for r in grid if r["has_report"] == "1"],
             f"{ms} ms PHY")
    positions = np.arange(len(windows))
    axes[0, 0].bar(positions - .18, [int(r["measurements"]) for r in metrics], .36, label="Tümü")
    axes[0, 0].bar(positions + .18, [int(r["neighbor_measurements"]) for r in metrics],
                   .36, label="Neighbor")
    axes[0, 0].set_ylabel("PHY raporu")
    axes[0, 0].legend()
    carried = [100 - a - b for a, b in zip(fresh, no_report)]
    axes[0, 1].bar(positions, fresh, label="Yeni")
    axes[0, 1].bar(positions, carried, bottom=fresh, label="Taşınan")
    axes[0, 1].bar(positions, no_report, bottom=np.asarray(fresh) + carried, label="Rapor yok")
    axes[0, 1].set_ylabel("20 ms görünümündeki pay (%)")
    axes[0, 1].legend()
    axes[1, 0].set(xlabel="Ölçüm yaşı (ms)", ylabel="Ampirik birikimli oran")
    axes[1, 0].legend(fontsize=8)
    axes[1, 1].bar(positions, [float(r["wall_seconds"]) for r in metrics], color="#57728e")
    axes[1, 1].set_ylabel("Duvar saati (s)")
    for ax in (axes[0, 0], axes[0, 1], axes[1, 1]):
        ax.set_xticks(positions, [f"{ms} ms" for ms in windows])
        ax.set_xlabel("PHY penceresi")
    save(fig, output, "measurement-windows")


def main():
    """Read simulation outputs and generate the verification figures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validation", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--imsi", action="append", help="IMSI to plot, repeat for multiple UEs")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    baseline = args.validation / "baseline-10s"
    measurements = list(records(baseline, "measurements.csv"))
    starts = list(records(baseline, "handover-start.csv"))
    successes = list(records(baseline, "handover-success.csv"))
    routes = defaultdict(dict)
    speeds, ages = [], []
    for row in records(baseline, "grid.csv"):
        time = int(row["time_ns"])
        route = routes[row["imsi"]]
        if time not in route:
            route[time] = float(row["x_m"]), float(row["y_m"])
            speeds.append(float(row["speed_mps"]))
        if row["has_report"] == "1":
            ages.append(int(row["age_ns"]) / 1e6)
    plt.rcParams.update({"axes.grid": True, "grid.alpha": .23, "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42})
    topology(baseline, routes, starts, successes, args.output)
    print("RSRP IMSI:", ", ".join(rsrp_series(measurements, starts, successes, args.imsi, args.output)))
    distributions(measurements, speeds, ages, args.output)
    compare(args.validation, args.output)
    for name, samples in (
        ("serving RSRQ (dB)", [float(r["rsrq_db"]) for r in measurements if r["is_serving"] == "1"]),
        ("neighbor RSRQ (dB)", [float(r["rsrq_db"]) for r in measurements if r["is_serving"] == "0"]),
        ("speed (m/s)", speeds), ("report age (ms)", ages),
    ):
        print(f"{name}: n={len(samples)} p05/p50/p95={np.quantile(samples, [.05, .5, .95])}")


if __name__ == "__main__":
    main()
