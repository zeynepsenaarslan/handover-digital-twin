"""Calculate a one-sided residual bound from the independent validation runs."""
import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "dataset"))
from train import load, matrix


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    tables, provenance = load(sorted(path.parent for path in args.data.glob("*/coverage.json")))
    with args.model.open("rb") as stream:
        artifact = pickle.load(stream)
    horizon = artifact["horizon_ms"]
    truth = tables["validation"][f"target_{horizon}"].to_numpy()
    prediction = artifact["model"].predict(matrix(tables["validation"], artifact["features"]))
    valid = np.isfinite(truth) & np.isfinite(prediction)
    if not valid.any():
        raise ValueError("No validation targets available")
    q = float(np.quantile(truth[valid] - prediction[valid], 0.95, method="higher"))
    result = {"horizon_ms": horizon, "upper_residual_q95_db": q,
              "calibration_split": "validation", "validation_samples": int(valid.sum()),
              "model": str(args.model.resolve()), "data": str(args.data.resolve()),
              "runs": provenance}
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
