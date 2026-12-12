"""Read-only PHY continuity and existing forecast audit."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq


def continuity(run):
    series = defaultdict(list)
    with (run / "measurements.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            t = int(row["time_ns"])
            if t >= 200_000_000:
                key = (int(row["imsi"]), int(row["bwp"]), int(row["measured_cell"]))
                series[key].append((t, float(row["rsrp_dbm"]), float(row["x_m"]), float(row["y_m"])))
    links = [np.array(values) for values in series.values()]
    windows = {}
    for lag in (1, 5, 10, 25):
        samples, distances = [], []
        for link in links:
            paired = link[lag:] - link[:-lag]
            exact = paired[:, 0] == lag * 20_000_000
            samples.extend(paired[exact, 1])
            distances.extend(np.linalg.norm(paired[exact, 2:4], axis=1))
        diff = np.asarray(samples)
        windows[lag * 20] = {
            "pairs": len(diff), "median_distance_m": float(np.median(distances)),
            "median_abs_delta_db": float(np.median(np.abs(diff))),
            "p95_abs_delta_db": float(np.percentile(np.abs(diff), 95)),
            "semivariance_db2": float(np.mean(diff**2) / 2),
        }
    return windows


def forecast(folder):
    metrics = {}
    for h in (100, 200, 500):
        table = pq.read_table(folder / f"predictions-{h}ms.parquet")
        target_all = table[f"target_{h}"].to_numpy()
        valid = np.isfinite(target_all)
        target = target_all[valid]
        yh = target > 3
        metrics[h] = {}
        for model in ("Persistence", "RF temel", "RF ek"):
            pred = table[model].to_numpy()[valid]
            ph = pred > 3
            error = abs(pred-target)
            metrics[h][model] = {
                "n": len(target), "positive_3db": int(yh.sum()), "mae_db": float(error.mean()),
                "threshold_accuracy": float((yh == ph).mean()),
                "threshold_precision": float((ph & yh).sum()/max(1, ph.sum())),
                "threshold_recall": float((ph & yh).sum()/max(1, yh.sum())),
                "near_threshold_mae_db": float(error[abs(target-3) <= 3].mean()),
            }
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path)
    parser.add_argument("runs", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps({"continuity": {p.name: continuity(p) for p in args.runs},
                      "forecast_test": forecast(args.models)}, indent=2, ensure_ascii=False))
