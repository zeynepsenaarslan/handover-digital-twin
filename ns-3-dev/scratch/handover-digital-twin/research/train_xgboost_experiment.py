"""Save a 200 ms XGBoost model trained on the existing independent groups."""
import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous_research", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("calibration", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.previous_research))
    import benchmark
    tables, runs = benchmark.load(sorted(p.parent for p in args.data.glob("*/coverage.json")))
    features = {s: benchmark.matrix(t, benchmark.build.BASE) for s, t in tables.items()}
    truth = {s: t["target_200"].to_numpy() for s, t in tables.items()}
    model = benchmark.xgboost(tables, features, truth)
    valid = np.isfinite(truth["validation"])
    residual = truth["validation"][valid] - model.predict(features["validation"])[valid]
    quantile = float(np.quantile(residual, .95, method="higher"))
    with args.artifact.open("xb") as stream:
        pickle.dump({"model": model, "features": benchmark.build.BASE, "horizon_ms": 200,
                     "training_runs": runs, "model_selection": "validation early stopping"}, stream)
    with args.calibration.open("x") as stream:
        json.dump({"model": str(args.artifact.resolve()), "horizon_ms": 200,
                   "upper_residual_q95_db": quantile, "validation_samples": int(valid.sum()),
                   "calibration_split": "validation",
                   "limitation": "validation reused for early stopping and calibration"}, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
