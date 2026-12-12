"""Build candidate rows from causal grid features and exact-time PHY targets."""

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "decision_engine"))
from replay import LoadWindow, batches

MS = 1_000_000
HORIZONS = (100, 200, 500)
LAGS = (20, 40, 100)
BASE = ["speed_mps", "serving_rsrp", "candidate_rsrp", "delta_rsrp"] + [
    f"{kind}_lag_{lag}" for lag in LAGS for kind in ("serving", "candidate", "delta")
] + ["delta_change_20"]
EXTRA = ["heading_cos", "heading_sin", "serving_age_ms", "candidate_age_ms",
         "serving_prb", "candidate_prb", "missing_serving_prb", "missing_candidate_prb"] + [f"missing_{name}" for name in BASE if "_lag_" in name]


def parse_args(run):
    return dict(line[2:].split("=", 1) for line in (run / "arguments.txt").read_text().splitlines()
                if line.startswith("--"))


def number(value):
    result = float(value or "nan")
    return result if math.isfinite(result) else None


def delta(candidate, serving):
    return None if candidate is None or serving is None else candidate - serving


class PhyWindow:
    """Retain the raw interval needed to audit provenance and label a single grid batch."""

    def __init__(self, run):
        self.stream = batches(run / "measurements.csv")
        self.next = next(self.stream, None)
        self.frames = {}

    def advance(self, first, last):
        for timestamp in list(self.frames):
            if timestamp < first:
                del self.frames[timestamp]
        while self.next and self.next[0] <= last:
            timestamp, rows = self.next
            if timestamp >= first:
                frame = {}
                for row in rows:
                    key = int(row["imsi"]), int(row["bwp"]), int(row["measured_cell"])
                    if key in frame:
                        raise ValueError(f"Duplicate PHY key at {timestamp}: {key}")
                    frame[key] = row["rsrp_dbm"], row.get("rsrq_db")
                self.frames[timestamp] = frame
            self.next = next(self.stream, None)



def candidate_features(t, imsi, bwp, serving, candidate, row, fresh, history, utilization):
    """Shared offline/live feature assembly. Inputs are observations only."""
    skey = imsi, bwp, serving
    ckey = imsi, bwp, candidate
    s, s_age = fresh[skey]
    c, c_age = fresh[ckey]
    vx, vy = float(row["vx_mps"]), float(row["vy_mps"])
    norm = math.hypot(vx, vy)
    features = dict(time_ns=t, imsi=imsi,
                    bwp=bwp, serving_cell=serving, candidate_cell=candidate,
                    speed_mps=float(row["speed_mps"]), heading_cos=vx/norm if norm else 0,
                    heading_sin=vy/norm if norm else 0, serving_rsrp=s, candidate_rsrp=c,
                    delta_rsrp=c-s, serving_age_ms=s_age, candidate_age_ms=c_age,
                    serving_prb=utilization.get(serving),
                    candidate_prb=utilization.get(candidate))
    for role in ("serving", "candidate"):
        features[f"missing_{role}_prb"] = int(features[f"{role}_prb"] is None)
    for lag in LAGS:
        past = history.get(t - lag * MS, {})
        prev_s = past.get(skey, (None,))[0]
        prev_c = past.get(ckey, (None,))[0]
        for kind, value in (("serving", prev_s), ("candidate", prev_c),
                            ("delta", delta(prev_c, prev_s))):
            key = f"{kind}_lag_{lag}"
            features[key] = value
            features[f"missing_{key}"] = int(value is None)
    features["delta_change_20"] = delta(c-s, features["delta_lag_20"])
    return features

def generate(run, run_id, family, split, report, top_k):
    args = parse_args(run)
    stop = round(float(args["duration"]) * 1e9)
    cutoff = round(float(args.get("evaluationStart", args.get("stationarySeconds", "0"))) * 1e9)
    age_limit = int(args["measurementMs"]) * MS
    phy = PhyWindow(run)
    slots = run / "prb-slots.csv"
    load = (LoadWindow(slots, MS // 2 ** int(args["numerology"]), 100 * MS)
            if slots.exists() else None)
    history = {}
    for t, rows in batches(run / "grid.csv"):
        if t >= stop:
            break
        phy.advance(t - age_limit, t + max(HORIZONS) * MS)
        usage = load.advance(t) if load else {}
        fresh = {}
        observations = defaultdict(dict)
        for row in rows:
            imsi, bwp, cell = (int(row[k]) for k in ("imsi", "bwp", "measured_cell"))
            key = imsi, bwp, cell
            observations[imsi, bwp][cell] = row
            if t >= cutoff:
                report["grid_rows"] += 1
            if row["has_report"] != "1":
                if t >= cutoff:
                    report["grid_missing"] += 1
                continue
            seen = int(row["report_time_ns"])
            age = int(row["age_ns"])
            if age != t - seen or age < 0:
                raise ValueError(f"Invalid report timestamp for {key} at {t}")
            if age > age_limit:
                if t >= cutoff:
                    report["grid_stale"] += 1
                continue
            actual = phy.frames.get(seen, {}).get(key)
            if actual != (row["rsrp_dbm"], row.get("rsrq_db")):
                raise ValueError(f"Provenance mismatch for {key} at {seen}")
            value = number(row["rsrp_dbm"])
            if value is not None:
                fresh[key] = value, age / MS
            elif t >= cutoff:
                report["grid_nonfinite"] += 1
        history[t] = fresh
        for stamp in list(history):
            if stamp < t - max(LAGS) * MS:
                del history[stamp]
        if t < cutoff:
            continue
        for (imsi, bwp), cells in observations.items():
            report["decisions"] += 1
            serving_ids = {int(row["serving_cell"]) for row in cells.values()}
            if len(serving_ids) != 1:
                raise ValueError(f"Ambiguous serving at {t}, {imsi}, {bwp}")
            serving, = serving_ids
            skey = imsi, bwp, serving
            if skey not in fresh:
                report["without_serving"] += 1
                continue
            candidates = sorted((-fresh[imsi, bwp, c][0], c) for c in cells
                                if c != serving and (imsi, bwp, c) in fresh)[:top_k]
            if not candidates:
                report["without_candidate"] += 1
            for _, candidate in candidates:
                ckey = imsi, bwp, candidate
                features = dict(run_id=run_id, family=family, split=split,
                                **candidate_features(t, imsi, bwp, serving, candidate,
                                                     cells[serving], fresh, history,
                                                     usage.get(bwp, {})))
                for key in BASE + EXTRA:
                    if features[key] is None:
                        report[f"missing_feature_{key}"] += 1
                for horizon in HORIZONS:
                    target_time = t + horizon * MS
                    target = phy.frames.get(target_time, {}) if target_time < stop else {}
                    future = delta(number(target.get(ckey, ("",))[0]),
                                   number(target.get(skey, ("",))[0]))
                    features[f"target_{horizon}"] = future
                    status = ("censored" if target_time >= stop else
                              "missing" if future is None else "exact")
                    report[f"target_{horizon}_{status}"] += 1
                report["examples"] += 1
                yield features


def route_fingerprint(run):
    """Fingerprint the first recorded UE positions and velocity, without PHY values."""
    _, grid = next(batches(run / "grid.csv"))
    coordinates = {}
    for row in grid:
        coordinates[row["imsi"]] = [row[k] for k in
                                    ("x_m", "y_m", "z_m", "vx_mps", "vy_mps", "vz_mps")]
    return hashlib.sha256(json.dumps(coordinates, sort_keys=True).encode()).hexdigest()


def build(run, output, family, split, top_k):
    if not (run / "summary.csv").exists():
        raise ValueError(f"Incomplete run: {run}")
    output.mkdir(parents=True)
    report = Counter()
    args = parse_args(run)
    run_id = f"{run.parent.name}/{run.name}"
    stream = iter(generate(run, run_id, family, split, report, top_k))
    first = next(stream, None)
    if first is None:
        raise ValueError("No candidate rows")
    import pyarrow as pa
    import pyarrow.parquet as pq

    schema = pa.schema([(key, pa.string() if isinstance(value, str) else
                         pa.int64() if isinstance(value, int) else pa.float64())
                        for key, value in first.items()])
    with pq.ParquetWriter(output / "examples.parquet", schema, compression="zstd") as writer:
        chunk = [first]
        for row in stream:
            chunk.append(row)
            if len(chunk) >= 10_000:
                writer.write_table(pa.Table.from_pylist(chunk, schema=schema))
                chunk.clear()
        if chunk:
            writer.write_table(pa.Table.from_pylist(chunk, schema=schema))
    coverage = {}
    for horizon in HORIZONS:
        counts = {status: report[f"target_{horizon}_{status}"]
                  for status in ("exact", "missing", "censored")}
        uncensored = counts["exact"] + counts["missing"]
        coverage[horizon] = dict(
            counts, coverage_uncensored=counts["exact"] / uncensored if uncensored else None)
    metadata = dict(run_id=run_id, family=family, split=split, seed=int(args["seed"]),
                    rng_run=int(args["run"]), route_group=f'{args["seed"]}:{args["run"]}',
                    route_fingerprint=route_fingerprint(run),
                    top_k=top_k, basic_features=BASE, extra_features=EXTRA,
                    forecast_ms=list(HORIZONS), primary_ms=200, counts=dict(report),
                    feature_missing_fraction={key: report[f"missing_feature_{key}"] /
                                              report["examples"] for key in BASE + EXTRA},
                    anchor_missing_fraction=sum(report[key] for key in
                                                ("grid_missing", "grid_stale", "grid_nonfinite")) /
                                            report["grid_rows"],
                    coverage=coverage)
    (output / "coverage.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps(metadata, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--family", default="reference")
    parser.add_argument("--split", choices=("pilot", "train", "validation", "test"), default="pilot")
    parser.add_argument("--top-k", type=int, default=3, choices=range(2, 22))
    args = parser.parse_args()
    build(args.run, args.output, args.family, args.split, args.top_k)


if __name__ == "__main__":
    main()
