"""Compare saved model predictions against logged live features and decisions."""
import csv
import json
import math
import pickle
import sys
from collections import Counter
from pathlib import Path
import numpy as np

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project / 'dataset'))
from build import BASE
run = Path(sys.argv[1])
model_path = Path(sys.argv[2])
output = Path(sys.argv[3])
with model_path.open('rb') as stream:
    artifact = pickle.load(stream)
if artifact['features'] != BASE or artifact['horizon_ms'] != 100 or len(BASE) != 14:
    raise ValueError('Feature order or horizon mismatch')
rows = []
with (run / 'twin-features.csv').open(newline='') as stream:
    for row in csv.DictReader(stream):
        if all(row[name] and math.isfinite(float(row[name])) for name in BASE):
            rows.append(row)
values = np.array([[float(row[name]) for name in BASE] for row in rows])
predictions = artifact['model'].predict(values)
lookup = {(r['time_ns'], r['imsi'], r['candidate_cell']): float(p) for r, p in zip(rows, predictions)}
errors = []
with (run / 'twin-evidence.csv').open(newline='') as stream:
    for row in csv.DictReader(stream):
        if row['predicted_delta_200_db']:
            key = row['time_ns'], row['imsi'], row['candidate_cell']
            errors.append(abs(float(row['predicted_delta_200_db']) - lookup[key]))
if not errors or max(errors) > 1e-5:
    raise ValueError('Live and reloaded predictions differ')
with (run / 'guard-decisions.csv').open(newline='') as stream:
    decisions = list(csv.DictReader(stream))
with (run / 'twin-ipc.csv').open(newline='') as stream:
    ipc = Counter(row['status'] for row in csv.DictReader(stream))
result = {'feature_order': BASE, 'horizon_ms': 100, 'complete_feature_rows': len(rows),
          'verified_live_predictions': len(errors), 'maximum_prediction_difference_db': max(errors),
          'guard_proposals': len(decisions), 'guard_proposals_with_forecast': sum(bool(r['forecast_db']) for r in decisions),
          'guard_reasons': dict(Counter(r['guard_reason'] for r in decisions)), 'ipc_status': dict(ipc),
          'missing_handling': 'Live twin excludes any row with a missing required feature; XGBoost itself can consume missing values.'}
with output.open('x') as stream:
    json.dump(result, stream, indent=2)
    stream.write('\n')
print(json.dumps(result, indent=2))
