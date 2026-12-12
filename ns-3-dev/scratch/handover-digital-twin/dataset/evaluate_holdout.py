"""Evaluate frozen 200 ms Random Forests on the excluded 30 s reference."""
import argparse
import json
import pickle
import time
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from train import matrix, metrics

def evaluate(data, models, output):
    meta = json.loads((data / "coverage.json").read_text())
    training = json.loads((models / "report.json").read_text())
    if meta["split"] != "pilot" or any(
        any(meta[k] == run[k] for k in ("run_id", "route_group", "route_fingerprint"))
        for run in training["runs"]
    ):
        raise ValueError("Reference must be independent of all model splits")
    table = pq.read_table(data / "examples.parquet")
    y = table["target_200"].to_numpy()
    speed = table["speed_mps"].to_numpy()
    ages = np.maximum(table["serving_age_ms"].to_numpy(), table["candidate_age_ms"].to_numpy())
    seconds = table["time_ns"].to_numpy() / 1e9
    output.mkdir(parents=True)
    result = {}
    for name in ("persistence", "basic", "extended"):
        if name == "persistence":
            x = matrix(table, ["delta_rsrp"])
            predict = lambda values: values[:, 0]
        else:
            with (models / f"rf-{name}-200ms.pkl").open("rb") as file:
                saved = pickle.load(file)
            x = matrix(table, saved["features"])
            predict = saved["model"].predict
        prediction = predict(x)
        times = []
        for start in range(0, min(15_000, len(x)-149), 150):
            began = time.perf_counter_ns()
            predict(x[start:start+150])
            times.append((time.perf_counter_ns()-began)/1e6)
        bands = {
            "time_s": (seconds, (2, 5, 10, 20, 30)),
            "speed_mps": (speed, (0, 5, 10, 15, 21)),
            "age_ms": (ages, (0, 10, 20, 21, 100)),
        }
        grouped = {}
        for metric, (values, boundaries) in bands.items():
            grouped[metric] = {}
            for low, high in zip(boundaries, boundaries[1:]):
                mask = (values >= low) & (values < high) & np.isfinite(y)
                if np.any(mask):
                    error = prediction[mask]-y[mask]
                    grouped[metric][f"[{low},{high})"] = dict(
                        n=int(mask.sum()), mae_db=float(np.abs(error).mean()),
                        rmse_db=float(np.sqrt(np.mean(error**2))))
        result[name] = {**metrics(table,y,prediction), "groups": grouped,
                        "batch_150_ms_median": float(np.median(times)),
                        "batch_150_ms_p95": float(np.percentile(times,95))}
    (output / "holdout.json").write_text(json.dumps(result,indent=2) + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("data", "models", "output"):
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    evaluate(args.data,args.models,args.output)
