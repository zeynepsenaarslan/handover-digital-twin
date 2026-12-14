"""Choose classification operating points on validation and evaluate on test."""
import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score, precision_recall_curve, precision_score, recall_score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous_research", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("rf_model", type=Path)
    parser.add_argument("xgb_model", type=Path)
    parser.add_argument("gru_model", type=Path)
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
    features = {s: benchmark.matrix(t, benchmark.build.BASE) for s, t in tables.items()}
    truth = {s: t["target_200"].to_numpy() for s, t in tables.items()}
    with args.rf_model.open("rb") as stream:
        rf = pickle.load(stream)["model"]
    with args.xgb_model.open("rb") as stream:
        xgb = pickle.load(stream)["model"]
    raw = {s: recurrent.sequence(t) for s, t in tables.items()}
    center = np.nanmean(raw["train"], axis=(0, 1))
    scale = np.nanstd(raw["train"], axis=(0, 1))
    scale = np.where(scale > 0, scale, 1)
    seq = {s: torch.tensor(np.concatenate((np.nan_to_num((x-center)/scale), ~np.isfinite(x)), axis=-1),
                           dtype=torch.float32) for s, x in raw.items()}
    gru, epoch = recurrent.train(seq, truth, nn.GRU)
    closure = {name: cell.cell_contents for name, cell in zip(gru.__code__.co_freevars, gru.__closure__)}
    with args.gru_model.open("xb") as stream:
        torch.save({"state_dict": closure["model"].state_dict(),
                    "input_center": center.tolist(), "input_scale": scale.tolist(),
                    "target_center": closure["target_center"], "target_scale": closure["target_scale"],
                    "lag_ms": [100, 40, 20, 0], "feature_order": ["serving", "candidate", "delta", "speed", "lag"],
                    "hidden_size": 24, "input_width": int(seq["train"].shape[-1]),
                    "horizon_ms": 200, "validation_best_epoch": epoch}, stream)
    predictors = {"persistence": lambda a: a[:, 3], "rf": rf.predict, "xgboost": xgb.predict,
                  "gru": gru}
    output = {"runs": runs, "target": "future fixed-pair RSRP delta > 3 dB",
              "selection": "maximum F1 on validation only", "models": {}}
    for name, predict in predictors.items():
        predictions = {s: predict(seq[s] if name == "gru" else features[s]) for s in ("validation", "test")}
        mask = np.isfinite(truth["validation"])
        p, r, thresholds = precision_recall_curve(truth["validation"][mask] > 3,
                                                   predictions["validation"][mask])
        f1 = np.divide(2*p[:-1]*r[:-1], p[:-1]+r[:-1], out=np.zeros_like(thresholds),
                       where=(p[:-1]+r[:-1]) > 0)
        index = int(np.argmax(f1))
        threshold = float(thresholds[index])
        mask = np.isfinite(truth["test"])
        actual = truth["test"][mask] > 3
        scored = predictions["test"][mask] >= threshold
        output["models"][name] = {"selected_prediction_threshold_db": threshold,
                                  "validation_f1": float(f1[index]),
                                  "test_precision": float(precision_score(actual, scored, zero_division=0)),
                                  "test_recall": float(recall_score(actual, scored, zero_division=0)),
                                  "test_f1": float(f1_score(actual, scored, zero_division=0))}
    with args.output.open("x") as stream:
        json.dump(output, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
