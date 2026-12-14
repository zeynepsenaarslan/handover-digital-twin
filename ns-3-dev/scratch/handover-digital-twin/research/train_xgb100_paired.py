"""Train and calibrate the 100 ms XGBoost model using existing run splits."""
import json
import pickle
import sys
from pathlib import Path
import numpy as np

project = Path(__file__).resolve().parents[1]
previous = Path.home() / 'projects/handover-digital-twin-performance/ns-3-dev/scratch/handover-digital-twin'
sys.path.insert(0, str(previous / 'research'))
import benchmark

output = project / 'results/xgb100-paired-01'
data = previous / 'results/forecast-comparison-01/data'
tables, runs = benchmark.load(sorted(p.parent for p in data.glob('*/coverage.json')))
features = {split: benchmark.matrix(table, benchmark.build.BASE) for split, table in tables.items()}
truth = {split: table['target_100'].to_numpy() for split, table in tables.items()}
model = benchmark.xgboost(tables, features, truth)
valid = np.isfinite(truth['validation'])
residual = truth['validation'][valid] - model.predict(features['validation'][valid])
quantile = float(np.quantile(residual, .95, method='higher'))
artifact = output / 'xgboost-100.pkl'
with artifact.open('xb') as stream:
    pickle.dump({'model': model, 'features': benchmark.build.BASE, 'horizon_ms': 100,
                 'training_runs': runs, 'model_selection': 'validation early stopping'}, stream)
calibration = {'model': str(artifact), 'horizon_ms': 100, 'upper_residual_q95_db': quantile,
               'calibration_split': 'validation', 'validation_samples': int(valid.sum()),
               'limitation': 'validation reused for early stopping and calibration',
               'best_iteration': int(model.best_iteration)}
with (output / 'calibration-100.json').open('x') as stream:
    json.dump(calibration, stream, indent=2)
    stream.write('\n')
print(json.dumps(calibration, indent=2))
