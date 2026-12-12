#!/usr/bin/env bash
# Run from the ns-3 root. The reference pilot is launched separately.
set -euo pipefail
root=${1:?Pass the output root that contains the 30 s reference run}
python=${2:?Pass the ML environment Python executable}
project=scratch/handover-digital-twin
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export MPLCONFIGDIR="$root/matplotlib-cache"
if ! grep -q 'Exit status: 0' "$root/reference.time"; then
    echo 'Reference process did not finish successfully' >&2
    exit 1
fi

check_coverage() {
    "$python" - "$1" <<'PY'
import json
import sys
from pathlib import Path
counts = json.loads(Path(sys.argv[1]).read_text())["counts"]
for horizon in (100, 200, 500):
    if not counts.get(f"target_{horizon}_exact", 0):
        raise SystemExit(f"No observed forecast targets: {horizon} ms")
PY
}

if [[ ! -f "$root/reference-data/coverage.json" ]]; then
    python3 "$project/verify-output.py" --disk-index "$root/reference" > "$root/reference.verify"
    python3 "$project/dataset/pilot_checks.py" "$root/reference" > "$root/reference.boundary.json"
    python3 "$project/audit-decision-grid.py" --disk-index "$root/reference" > "$root/reference.audit.json"
    "$python" "$project/dataset/build.py" "$root/reference" "$root/reference-data" > "$root/reference.build"
fi
check_coverage "$root/reference-data/coverage.json"
echo '30 s reference validation and exact-target coverage passed'

manifest="$root/campaign.tsv"
if [[ ! -e "$manifest" ]]; then cp "$project/dataset/campaign.tsv" "$manifest"; fi
base="--sites=7 --sectors=3 --ues=50 --duration=1.4 --evaluationStart=0.35 --measurementMs=20 --gridMs=20 --trafficStart=0.15 --packetSize=1200 --directional=1 --downtilt=6 --srs=0 --gnbRows=2 --gnbColumns=2"
data=()
while IFS=$'\t' read -r family split seed; do
    if [[ $family == family ]]; then continue; fi
    run="$root/$family-$seed"
    packet=12
    extra=""
    if [[ $family == buildings || $family == combined ]]; then
        extra="--condition=Buildings --buildingsFile=$project/validation-buildings.csv"
    fi
    if [[ $family == uneven || $family == combined ]]; then
        packet=75
        extra="$extra --trafficDemandFile=$project/results/pilot-prep.0RSRSf/uneven-demand.csv"
    fi
    if [[ ! -e "$run" ]]; then
        printf 'Starting %s seed=%s split=%s\n' "$family" "$seed" "$split"
        /usr/bin/time -v -o "$run.time" ./ns3 run --no-build \
            "handover-digital-twin $base --seed=$seed --packetIntervalMs=$packet $extra --output=$run" \
            > "$run.log" 2>&1
    fi
    if [[ ! -f "$run/summary.csv" ]]; then
        echo "Incomplete simulation path needs inspection: $run" >&2
        exit 1
    fi
    if [[ ! -f "$run-data/coverage.json" ]]; then
        python3 "$project/verify-output.py" "$run" > "$run.verify"
        python3 "$project/dataset/pilot_checks.py" "$run" > "$run.boundary.json"
        "$python" "$project/dataset/build.py" "$run" "$run-data" --family "$family" --split "$split" \
            > "$run.build"
    fi
    check_coverage "$run-data/coverage.json"
    data+=("$run-data")
    if [[ ${#data[@]} == 4 && ! -f "$root/models-smoke/report.json" ]]; then
        "$python" "$project/dataset/train.py" "$root/models-smoke" "${data[@]}" --only-200             > "$root/models-smoke.log"
    fi
done < "$manifest"
if [[ ! -f "$root/models/report.json" ]]; then
    "$python" "$project/dataset/train.py" "$root/models" "${data[@]}" > "$root/models.log"
fi
