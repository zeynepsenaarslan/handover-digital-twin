"""Train and benchmark independent-run Persistence and Random Forest models."""

import argparse
import json
import pickle
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline

from build import BASE, EXTRA, HORIZONS

GROUP = ["run_id", "time_ns", "imsi", "bwp", "serving_cell"]
SPLITS = ("train", "validation", "test")


def load(directories):
    sections = defaultdict(list)
    groups = {}
    fingerprints = {}
    runs = set()
    provenance = []
    for folder in directories:
        metadata = json.loads((folder / "coverage.json").read_text())
        split = metadata["split"]
        if split not in SPLITS:
            raise ValueError("Pilot datasets must stay outside the evaluation splits")
        group = metadata["route_group"]
        if groups.setdefault(group, split) != split:
            raise ValueError(f"Seed/run route group crosses splits: {group}")
        fingerprint = metadata["route_fingerprint"]
        if fingerprints.setdefault(fingerprint, split) != split:
            raise ValueError(f"Identical mobility snapshot crosses splits: {fingerprint}")
        if metadata["run_id"] in runs:
            raise ValueError(f'Duplicate run: {metadata["run_id"]}')
        runs.add(metadata["run_id"])
        table = pq.read_table(folder / "examples.parquet", use_threads=False)
        for key in ("split", "run_id", "family"):
            if set(table[key].unique().to_pylist()) != {metadata[key]}:
                raise ValueError(f"Metadata mismatch in {folder}: {key}")
        sections[split].append(table)
        provenance.append(metadata)
    if set(sections) != set(SPLITS):
        raise ValueError("Independent train, validation and test groups are required")
    return {split: pa.concat_tables(tables) for split, tables in sections.items()}, provenance


def matrix(table, names):
    return np.column_stack([table[column].to_numpy() for column in names])


def ranking(table, actual, predicted):
    buckets = defaultdict(list)
    for key, cell, target, estimate in zip(zip(*(table[k].to_pylist() for k in GROUP)),
                                           table["candidate_cell"].to_pylist(), actual, predicted):
        if np.isfinite(target):
            buckets[key].append((cell, target, estimate))
    top_correct = top_count = ordered = pairs = 0
    for items in buckets.values():
        if len(items) < 2:
            continue
        chosen = max(items, key=lambda item: (item[2], -item[0]))
        top_correct += chosen[1] == max(item[1] for item in items)
        top_count += 1
        for i, (_, truth, estimate) in enumerate(items):
            for _, other_truth, other_estimate in items[:i]:
                if truth == other_truth:
                    continue
                pairs += 1
                ordered += (truth - other_truth) * (estimate - other_estimate) > 0
    return {"top1_accuracy": top_correct / top_count if top_count else None,
            "ranking_groups": top_count, "ordered_pair_accuracy": ordered / pairs if pairs else None,
            "ordered_pairs": pairs}


def metrics(table, actual, predicted):
    observed = np.isfinite(actual)
    if not np.any(observed):
        raise ValueError("No observed forecast targets")
    error = predicted[observed] - actual[observed]
    return {**ranking(table, actual, predicted), "samples": int(observed.sum()),
            "positive_targets": int(np.count_nonzero(actual[observed] > 0)),
            "zero_targets": int(np.count_nonzero(actual[observed] == 0)),
            "mae_db": float(np.mean(np.abs(error))), "rmse_db": float(np.sqrt(np.mean(error**2))),
            "sign_accuracy": float(np.mean(np.sign(predicted[observed]) == np.sign(actual[observed])))}


def latency(predict, values):
    predict(values[:1])
    times = []
    for index in range(64):
        sample = values[index % len(values):index % len(values)+1]
        start = time.perf_counter_ns()
        predict(sample)
        times.append(time.perf_counter_ns() - start)
    batch = values[:4096]
    batched = []
    for _ in range(5):
        start = time.perf_counter_ns()
        predict(batch)
        batched.append(time.perf_counter_ns() - start)
    return {"single_median_us": float(np.median(times) / 1000), "batch_size": len(batch),
            "batch_median_ms": float(np.median(batched) / 1e6)}


def plot(output, predictions, results, horizons):
    actual, values = predictions[200]
    fig, axes = plt.subplots(1, len(values), figsize=(4.5 * len(values), 4), layout="constrained")
    valid = np.flatnonzero(np.isfinite(actual))
    chosen = valid[::max(1, len(valid) // 4500)]
    for ax, (name, forecast) in zip(axes, values.items()):
        ax.scatter(actual[chosen], forecast[chosen], s=4, alpha=0.25)
        limits = [min(actual[chosen].min(), forecast[chosen].min()),
                  max(actual[chosen].max(), forecast[chosen].max())]
        ax.plot(limits, limits, "--", color="gray")
        ax.set(xlabel="Gerçek RSRP farkı (dB)", ylabel="Tahmin (dB)", title=name)
    fig.savefig(output / "actual-vs-predicted-200ms.png", dpi=150)
    plt.close(fig)
    fig, ax = plt.subplots(layout="constrained")
    for name, forecast in values.items():
        ax.hist(forecast[valid] - actual[valid], bins=70, density=True, histtype="step", label=name)
    ax.set(xlabel="Tahmin hatası (dB)", ylabel="Yoğunluk")
    ax.legend()
    fig.savefig(output / "error-distribution-200ms.png", dpi=150)
    plt.close(fig)
    fig, ax = plt.subplots(layout="constrained")
    ordered_horizons = sorted(horizons)
    for name in values:
        ax.plot(ordered_horizons, [results[str(h)][name].get("test_common_horizons", results[str(h)][name]["test"])["mae_db"] for h in ordered_horizons],
                marker="o", label=name)
    ax.set(xlabel="Tahmin ufku (ms)", ylabel="Test MAE (dB)", xticks=sorted(horizons))
    ax.legend()
    fig.savefig(output / "horizon-comparison.png", dpi=150)
    plt.close(fig)


def train(datasets, output, trees, horizons):
    tables, provenance = load(datasets)
    output.mkdir(parents=True)
    results, predictions = {}, {}
    for horizon in horizons:
        y = {split: table[f"target_{horizon}"].to_numpy() for split, table in tables.items()}
        results[str(horizon)] = scores = {}
        forecasts = {}
        for name, features in {"Persistence": ["delta_rsrp"], "RF temel": BASE,
                               "RF ek": BASE + EXTRA}.items():
            x = {split: matrix(tables[split], features) for split in SPLITS}
            fit_seconds = None
            if name == "Persistence":
                def predict(values):
                    return values[:, 0]
            else:
                observed = np.isfinite(y["train"])
                model = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                                      RandomForestRegressor(n_estimators=trees, max_depth=14,
                                                            min_samples_leaf=5, n_jobs=1,
                                                            random_state=42))
                start = time.perf_counter()
                model.fit(x["train"][observed], y["train"][observed])
                fit_seconds = time.perf_counter() - start
                predict = model.predict
                tag = "basic" if name == "RF temel" else "extended"
                with (output / f"rf-{tag}-{horizon}ms.pkl").open("xb") as stream:
                    pickle.dump({"model": model, "features": features, "horizon_ms": horizon,
                                 "sklearn_version": sklearn.__version__}, stream)
            scores[name] = {"fit_seconds": fit_seconds}
            for split in ("validation", "test"):
                forecast = predict(x[split])
                scores[name][split] = metrics(tables[split], y[split], forecast)
                if split == "test":
                    forecasts[name] = forecast
                    family_column = np.asarray(tables[split]["family"].to_pylist())
                    scores[name]["test_by_family"] = {}
                    for family in np.unique(family_column):
                        mask = family_column == family
                        if np.any(np.isfinite(y[split][mask])):
                            scores[name]["test_by_family"][str(family)] = metrics(
                                tables[split].filter(pa.array(mask)), y[split][mask], forecast[mask])
            scores[name]["latency"] = latency(predict, x["test"])
        predictions[horizon] = y["test"], forecasts
        prediction_table = tables["test"].select(GROUP + ["candidate_cell", f"target_{horizon}"])
        for name, forecast in forecasts.items():
            prediction_table = prediction_table.append_column(name, pa.array(forecast))
        pq.write_table(prediction_table, output / f"predictions-{horizon}ms.parquet", compression="zstd")
        print(json.dumps({horizon: scores}, ensure_ascii=False), flush=True)
    common = np.logical_and.reduce([np.isfinite(predictions[h][0]) for h in horizons])
    if np.any(common):
        comparable = tables["test"].filter(pa.array(common))
        for horizon, (actual, forecasts) in predictions.items():
            for name, forecast in forecasts.items():
                results[str(horizon)][name]["test_common_horizons"] = metrics(
                    comparable, actual[common], forecast[common])
    plot(output, predictions, results, horizons)
    contract = {"primary_horizon_ms": 200, "horizons_ms": horizons, "basic_features": BASE,
                "extended_features": BASE + EXTRA, "sklearn_version": sklearn.__version__,
                "runs": provenance, "metrics": results}
    (output / "report.json").write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("datasets", type=Path, nargs="+")
    parser.add_argument("--trees", type=int, default=48)
    parser.add_argument("--only-200", action="store_true")
    args = parser.parse_args()
    train(args.datasets, args.output, args.trees, [200] if args.only_200 else [200, *(
        h for h in HORIZONS if h != 200)])
