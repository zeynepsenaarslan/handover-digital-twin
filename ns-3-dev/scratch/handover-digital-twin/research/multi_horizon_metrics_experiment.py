"""Complete model metrics for existing 100, 300 and 500 ms targets."""
import argparse
import json
from pathlib import Path
import pickle
import sys

import numpy as np
from sklearn.metrics import average_precision_score, f1_score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous_research", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.previous_research))
    import benchmark
    import recurrent
    import torch
    from torch import nn

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    tables, runs = benchmark.load(sorted(p.parent for p in args.data.glob("*/coverage.json")))
    features = {key: benchmark.matrix(value, benchmark.build.BASE) for key, value in tables.items()}
    raw = {key: recurrent.sequence(value) for key, value in tables.items()}
    center = np.nanmean(raw["train"], axis=(0, 1))
    scale = np.nanstd(raw["train"], axis=(0, 1))
    scale = np.where(scale > 0, scale, 1)
    sequences = {key: torch.tensor(np.concatenate((np.nan_to_num((x-center)/scale), ~np.isfinite(x)), axis=-1),
                                   dtype=torch.float32) for key, x in raw.items()}
    report = {"runs": runs, "horizons": {},
              "missing_exact_horizons_ms": [50, 150],
              "note": "Each horizon uses its own exact-label subset of the same run groups"}
    for horizon in (100, 300, 500):
        truth = {key: table[f"target_{horizon}"].to_numpy() for key, table in tables.items()}
        xgb = benchmark.xgboost(tables, features, truth)
        gru, best_epoch = recurrent.train(sequences, truth, nn.GRU)
        methods = {"persistence": lambda a: a[:, 3],
                   "linear": lambda a: np.where(np.isfinite(a[:, -1]),
                                                a[:, 3]+horizon/20*a[:, -1], a[:, 3]),
                   "xgboost": xgb.predict, "gru": gru}
        artifact = args.models / f"rf-basic-{horizon}ms.pkl"
        if artifact.exists():
            with artifact.open("rb") as stream:
                saved = pickle.load(stream)
            methods["rf_existing"] = saved["model"].predict
        results = {}
        for name, predict in methods.items():
            values = sequences["test"] if name == "gru" else features["test"]
            estimate, latency = benchmark.measured(predict, values)
            valid = np.isfinite(truth["test"]) & np.isfinite(estimate)
            actual = truth["test"][valid] > 3
            metrics = benchmark.scores(tables["test"], truth["test"], estimate)
            metrics["f1"] = float(f1_score(actual, estimate[valid] > 3, zero_division=0))
            metrics["pr_auc_average_precision"] = float(average_precision_score(actual, estimate[valid]))
            metrics["latency"] = latency
            results[name] = metrics
        report["horizons"][horizon] = {"models": results, "gru_validation_best_epoch": best_epoch,
                                       "xgb_validation_best_iteration": xgb.best_iteration}
        print(f"Finished {horizon} ms", flush=True)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
