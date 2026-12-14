"""Compare RF and XGBoost forecasts on the RF run's recorded proposal states."""
import csv
import json
import math
import pickle
import sys
import time
from collections import Counter
from pathlib import Path
import numpy as np

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project / 'dataset'))
from build import BASE
root = project / 'results/guarded-experiment-01'
out = project / 'results/xgb100-paired-01'
run = root / 'pilot-30s-guard-100'
with (root / 'calibration-100.json').open() as stream:
    rf_q = json.load(stream)['upper_residual_q95_db']
with (out / 'calibration-100.json').open() as stream:
    xgb_q = json.load(stream)['upper_residual_q95_db']
with (project / 'results/ml-pilot.72VTb1/models/rf-basic-100ms.pkl').open('rb') as stream:
    rf = pickle.load(stream)
with (out / 'xgboost-100.pkl').open('rb') as stream:
    xgb = pickle.load(stream)
if rf['features'] != BASE or xgb['features'] != BASE or rf['horizon_ms'] != 100 or xgb['horizon_ms'] != 100:
    raise ValueError('Model feature contract or horizon mismatch')
with (run / 'guard-decisions.csv').open(newline='') as stream:
    proposals = {(r['time_ns'], r['imsi'], r['target_cell']): r for r in csv.DictReader(stream)
                 if 2_000_000_000 <= int(r['time_ns']) < 30_000_000_000}
selected = []
with (run / 'twin-features.csv').open(newline='') as stream:
    for row in csv.DictReader(stream):
        key = row['time_ns'], row['imsi'], row['candidate_cell']
        if key in proposals and all(row[name] and math.isfinite(float(row[name])) for name in BASE):
            selected.append((row, proposals[key]))
values = np.asarray([[float(row[name]) for name in BASE] for row, _ in selected])
results = {}
for name, artifact, quantile in [('RF', rf, rf_q), ('XGBoost', xgb, xgb_q)]:
    model = artifact['model']
    model.predict(values[:1])
    single=[]; batch=[]
    for i in range(32):
        start=time.perf_counter_ns(); model.predict(values[i:i+1]); single.append((time.perf_counter_ns()-start)/1e6)
        start=time.perf_counter_ns(); model.predict(values[i:i+150]); batch.append((time.perf_counter_ns()-start)/1e6)
    prediction=model.predict(values)
    results[name] = {'prediction': prediction, 'q': quantile, 'single_p50_ms': float(np.median(single)),
                     'batch_150_p50_ms': float(np.median(batch))}
counts=Counter()
for i,(features, proposal) in enumerate(selected):
    bypass=proposal['safety_bypass']=='1'
    reversal=proposal['recent_reverse']=='1'
    rf_risk=results['RF']['prediction'][i]+rf_q<0
    xgb_risk=results['XGBoost']['prediction'][i]+xgb_q<0
    counts['rf_upper_negative']+=int(rf_risk)
    counts['xgb_upper_negative']+=int(xgb_risk)
    counts['different_risk_gate']+=int(rf_risk != xgb_risk)
    counts['different_gate_without_bypass_or_reversal']+=int(rf_risk != xgb_risk and not bypass and not reversal)
result={'source': str(run), 'proposals':len(proposals), 'matched_complete_proposals':len(selected),
        'scope':'Same recorded RF closed-loop states. Counterfactual gate comparison only, not closed-loop outcomes.',
        'counts':dict(counts), 'rf_quantile_db':rf_q,'xgboost_quantile_db':xgb_q,
        'latency':{name:{k:v for k,v in value.items() if k not in ('prediction','q')} for name,value in results.items()},
        'mean_abs_prediction_difference_db':float(np.mean(np.abs(results['RF']['prediction']-results['XGBoost']['prediction'])))}
with (out/'same-state-comparison.json').open('x') as stream:
    json.dump(result, stream, indent=2); stream.write('\n')
print(json.dumps(result, indent=2))
