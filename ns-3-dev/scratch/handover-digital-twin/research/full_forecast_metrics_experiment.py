"""Complete threshold metrics on the same grouped split and validation tuning."""
import argparse
import json
import pickle
import sys
from pathlib import Path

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
    tables, provenance = benchmark.load(sorted(p.parent for p in args.data.glob("*/coverage.json")))
    features = {s: benchmark.matrix(t, benchmark.build.BASE) for s, t in tables.items()}
    truth = {s: t["target_200"].to_numpy() for s, t in tables.items()}
    with (args.models / "rf-basic-200ms.pkl").open("rb") as stream:
        artifact = pickle.load(stream)
    methods = {
        "persistence": lambda a: a[:, 3],
        "linear": lambda a: np.where(np.isfinite(a[:, -1]), a[:, 3]+10*a[:, -1], a[:, 3]),
        "rf_existing": artifact["model"].predict,
    }
    xgb = benchmark.xgboost(tables, features, truth)
    methods["xgboost"] = xgb.predict
    sequences = {key: recurrent.sequence(table) for key, table in tables.items()}
    center = np.nanmean(sequences["train"], axis=(0, 1))
    scale = np.nanstd(sequences["train"], axis=(0, 1))
    scale = np.where(scale > 0, scale, 1)
    sequences = {key: torch.tensor(np.concatenate((np.nan_to_num((value-center)/scale),
                                                   ~np.isfinite(value)), axis=-1),
                                   dtype=torch.float32) for key, value in sequences.items()}
    gru, epoch = recurrent.train(sequences, truth, nn.GRU)
    output = {"horizon_ms": 200, "runs": provenance, "gru_best_validation_epoch": epoch,
              "xgboost_best_validation_iteration": xgb.best_iteration, "models": {}}
    for name, predict in list(methods.items()) + [("gru", gru)]:
        output["models"][name] = {}
        for split in ("validation", "test"):
            values = sequences[split] if name == "gru" else features[split]
            estimate, latency = benchmark.measured(predict, values)
            valid = np.isfinite(truth[split]) & np.isfinite(estimate)
            target = truth[split][valid] > 3
            record = benchmark.scores(tables[split], truth[split], estimate)
            record["f1"] = float(f1_score(target, estimate[valid] > 3, zero_division=0))
            record["pr_auc_average_precision"] = float(average_precision_score(target, estimate[valid]))
            record["latency"] = latency
            output["models"][name][split] = record
    with args.output.open("x") as stream:
        json.dump(output, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
