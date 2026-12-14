"""Audit completed RF/XGBoost runs and plot measured comparisons."""
import csv
import json
import math
import sys
from statistics import median
from collections import Counter, defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project / 'research'))
from audit_delayed_experiment import audit
from compare_delayed_experiment import check_routes, configuration

root = project / 'results/guarded-experiment-01'
out = project / 'results/xgb100-paired-01'
runs = {'A3': root / 'pilot-30s-a3-100', 'RF+PRB': root / 'pilot-30s-rf-prb-100',
        'Guarded RF': root / 'pilot-30s-guard-100', 'Guarded XGB': out / 'guard-30s'}
reference = configuration(runs['Guarded RF'])
comparison = configuration(runs['Guarded XGB'])
ignore = {'output', 'twinSocket'}
differences = {key: [reference.get(key), comparison.get(key)] for key in reference.keys() | comparison.keys()
               if key not in ignore and reference.get(key) != comparison.get(key)}
if differences:
    raise ValueError(f'Experiment configuration mismatch: {differences}')
route = check_routes(runs['Guarded RF'], runs['Guarded XGB'])
results = {}
for name, run in runs.items():
    result = audit(run)
    start, stop = round(result['evaluation_start_s'] * 1e9), round(result['stop_s'] * 1e9)
    with (run / 'handover-start.csv').open(newline='') as stream:
        result['started_handover'] = sum(start <= int(row['time_ns']) < stop for row in csv.DictReader(stream))
    cells = defaultdict(lambda: [0, 0])
    with (run / 'prb-slots.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            if start <= int(row['time_ns']) < stop:
                cells[row['cell']][0] += int(row['used_prb_symbols'])
                cells[row['cell']][1] += int(row['available_prb_symbols'])
    fractions = [used / available for used, available in cells.values() if available]
    with (run / 'twin-python-timing.csv').open(newline='') as stream:
        processing = sorted((int(row['reply_wall_ns']) - int(row['observed_wall_ns'])) / 1e6
                            for row in csv.DictReader(stream) if start <= int(row['time_ns']) < stop)
    result['twin_processing_wall_ms'] = {'p50': median(processing),
        'p95': processing[round(.95 * (len(processing) - 1))]} if processing else None
    result['cell_prb_mean'] = sum(fractions) / len(fractions)
    result['cell_prb_max'] = max(fractions)
    result['ping_pong_ratio'] = result['ping_pong'] / result['completed_handover'] if result['completed_handover'] else None
    if (run / 'guard-decisions.csv').exists():
        with (run / 'guard-decisions.csv').open(newline='') as stream:
            guard = [row for row in csv.DictReader(stream) if start <= int(row['time_ns']) < stop]
        result['guard_reasons'] = dict(Counter(row.get('guard_reason') or row['outcome'] for row in guard))
    results[name] = result
fields = [('completed_handover', 'Tamamlanan handover'), ('ping_pong_ratio', 'Ping-pong / tamamlanan HO'),
          ('goodput_mbps', 'Goodput (Mbit/s)'), ('packet_delay_mean_ms', 'Ortalama paket gecikmesi (ms)'),
          ('packet_delay_p95_ms', 'P95 paket gecikmesi (ms)'), ('whole_run_delivery_ratio', 'Koşu sonu teslim oranı'),
          ('cell_prb_mean', 'Ortalama hücre PRB oranı'), ('cell_prb_max', 'En yüksek hücre PRB oranı')]
fig, axes = plt.subplots(2, 4, figsize=(16, 8), layout='constrained')
colors = ['#203a5d', '#6887a4', '#db802c', '#7e583c']
for axis, (key, label) in zip(axes.flat, fields):
    vals = [results[name][key] for name in runs]
    bars = axis.bar(range(4), vals, color=colors)
    axis.bar_label(bars, fmt='%.2f', padding=3, fontsize=8)
    axis.set_title(label, fontsize=10)
    axis.set_xticks(range(4), ['A3', 'RF+PRB', 'Guard RF', 'Guard XGB'], rotation=25, ha='right', fontsize=8)
    axis.spines[['top', 'right']].set_visible(False)
fig.suptitle('30 s pilot · 21 hücre · 50 UE · seed 1 · 100 ms uygulama gecikmesi')
fig.savefig(out / 'karsilastirma.svg')
fig.savefig(out / 'karsilastirma.png', dpi=300)
with (out / 'comparison.json').open('x') as stream:
    json.dump({'route_validation': route, 'configuration_differences': differences, 'results': results,
               'ping_pong_denominator': 'completed handovers in evaluation window',
               'delivery_note': 'whole-run delivery includes packets queued/in flight at stop',
               'prb_note': 'mean and maximum across per-cell evaluation-window allocation ratios'}, stream, indent=2)
    stream.write('\n')
