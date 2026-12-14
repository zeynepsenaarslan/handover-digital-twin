"""Compare fixed-pair predictors on the existing independent-run splits."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import pickle
import sys
from time import perf_counter_ns

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dataset"))
import build
from train import load, matrix, metrics

HORIZONS = (50,100,150,200,300,500)


def expand(raw, output):
    import csv
    build.HORIZONS = HORIZONS
    with (Path(build.__file__).parent / "campaign.tsv").open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            family, split, seed = (row[key] for key in ("family","split","seed"))
            name = f"{family}-{seed}"
            build.build(raw/name, output/name, family, split, 3)


def scores(table, truth, pred):
    result = metrics(table, truth, pred)
    valid=np.isfinite(truth)
    target, guess=truth[valid]>3, pred[valid]>3
    tp=np.count_nonzero(target & guess)
    return dict(result, threshold_db=3, threshold_accuracy=float(np.mean(target==guess)),
                recall=tp/int(target.sum()) if target.any() else None,
                precision=tp/int(guess.sum()) if guess.any() else None)


def measured(predict, values):
    prediction=predict(values)
    times=defaultdict(list)
    for n in (1,150):
        for i in range(32):
            part=values[i*n:i*n+n]
            start=perf_counter_ns()
            predict(part)
            times[n].append((perf_counter_ns()-start)/1e6)
    return prediction, {str(n):dict(p50_ms=float(np.median(v)),p95_ms=float(np.percentile(v,95)))
                        for n,v in times.items()}


def xgboost(tables, x, y):
    from xgboost import XGBRegressor
    model=XGBRegressor(n_estimators=180, max_depth=4, learning_rate=.05, n_jobs=1,
                       random_state=19, tree_method="hist", early_stopping_rounds=12)
    masks={split:np.isfinite(y[split]) for split in ("train","validation")}
    model.fit(x["train"][masks["train"]],y["train"][masks["train"]],
              eval_set=[(x["validation"][masks["validation"]],y["validation"][masks["validation"]])],
              verbose=False)
    return model


def benchmark(data, models):
    tables, provenance=load(sorted(path.parent for path in data.glob("*/coverage.json")))
    x={s:matrix(t,build.BASE) for s,t in tables.items()}
    ages={key:{s:np.unique(t[key].to_numpy()).tolist() for s,t in tables.items()}
          for key in ("serving_age_ms","candidate_age_ms")}
    output=dict(runs=provenance, ages=ages, results={})
    for h in HORIZONS:
        y={s:t[f"target_{h}"].to_numpy() for s,t in tables.items()}
        coverage={s:int(np.isfinite(v).sum()) for s,v in y.items()}
        result=dict(exact_labels=coverage, models={})
        output["results"][h]=result
        if not all(coverage.values()):
            result["status"]="missing_exact_targets"
            continue
        methods={
            "persistence":lambda a:a[:,3],
            "linear":lambda a:np.where(np.isfinite(a[:,-1]),a[:,3]+h/20*a[:,-1],a[:,3]),
        }
        artifact=models/f"rf-basic-{h}ms.pkl"
        if artifact.is_file():
            with artifact.open("rb") as stream:
                saved=pickle.load(stream)
            assert saved["features"] == build.BASE and saved["horizon_ms"] == h
            methods["rf_existing"]=saved["model"].predict
        model=xgboost(tables,x,y)
        methods["xgboost"]=model.predict
        for name, predict in methods.items():
            estimate, times=measured(predict,x["test"])
            result["models"][name]=dict(scores(tables["test"],y["test"],estimate), latency=times)
        result["xgboost_validation_best_iteration"]=model.best_iteration
    return output


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--data",type=Path)
    args=p.parse_args()
    args.output.mkdir()
    data=args.data or args.output/"data"
    if args.data is None:
        expand(args.raw,data)
    report=benchmark(data,args.raw/"models")
    with (args.output/"report.json").open("x") as stream:
        json.dump(report,stream,indent=2)
