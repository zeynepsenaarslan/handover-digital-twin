"""Check live feature parity and summarize observed policy and transport outcomes."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median

from state import MS
from build import BASE, EXTRA, generate, parse_args


def read(run, name):
    with (run / f"{name}.csv").open(newline="") as file:
        return list(csv.DictReader(file))


def key(row):
    return tuple(int(row[field]) for field in
                 ("time_ns", "imsi", "bwp", "serving_cell", "candidate_cell"))


def parity(run):
    actual = {key(row): row for row in read(run, "twin-features")}
    cutoff = round(float(parse_args(run)["evaluationStart"]) * 1e9)
    checked = set()
    for row in generate(run, run.name, "reference", "pilot", Counter(), 3):
        k = key(row)
        if k not in actual:
            continue
        for feature in BASE + EXTRA:
            x, y = actual[k][feature], row[feature]
            if (y is None and x != "") or (y is not None and (not x or float(x) != y)):
                raise ValueError(f"Training/live mismatch at {k}: {feature}={x!r}/{y!r}")
        checked.add(k)
    expected = {k for k in actual if k[0] >= cutoff}
    if not checked or expected != checked:
        raise ValueError(f"Unmatched logged live features: {len(expected-checked)}")
    return len(checked)


def stats(values):
    return dict(n=len(values), median=median(values) if values else None,
                p95=sorted(values)[math.ceil(len(values)*0.95)-1] if values else None)


def summarize(run):
    summary = read(run, "summary")[0]
    options = parse_args(run)
    commands = read(run, "twin-commands")
    events = read(run, "external-handover-events")
    evidence = read(run, "twin-evidence")
    ipc = {r["observation_id"]: r for r in read(run, "twin-ipc")}
    timings = [r for r in read(run, "twin-python-timing") if ipc[r["observation_id"]]["status"] == "ok"]
    outcomes = Counter(r["event"] for r in events)
    packet = [r for r in read(run, "packet-rx") if r["duplicate"] == "0"]
    dt = float(options["duration"])-float(options["evaluationStart"])
    cutoff = round(float(options["evaluationStart"])*1e9)
    qos = read(run, "qos")
    after = [r for r in packet if int(r["rx_time_ns"]) >= cutoff]
    used, capacity = Counter(), Counter()
    for row in read(run, "prb-slots"):
        if int(row["time_ns"]) >= cutoff:
            used[row["cell"]] += int(row["used_prb_symbols"])
            capacity[row["cell"]] += int(row["available_prb_symbols"])
    paired = {}
    for command in commands:
        rows = [e for e in events if e["decision_id"] == command["decision_id"]]
        completed = next((e for e in rows if e["event"] == "completed"), None)
        if completed:
            t = int(completed["event_time_ns"])
            imsi = completed["imsi"]
            follow = [r for r in evidence if r["imsi"] == imsi and int(r["time_ns"]) > t]
            observed = bool(follow and follow[0]["source_cell"] == command["target_cell"])
            after_rx = sum(r["imsi"] == imsi and int(r["rx_time_ns"]) >= t for r in packet)
            paired[command["decision_id"]] = dict(returned_serving=observed,
                                                   delivered_after_completion=after_rx)
    transmitted = sum(int(r["tx_packets"]) for r in qos)
    delivered = sum(int(r["unique_rx_packets"]) for r in qos)
    delay_fields = ("observation_transfer_ns", "feature_ns", "model_ns", "decision_ns")
    delays = {k.removesuffix("_ns")+"_ms": stats([int(r[k])/MS for r in timings
                                                if k != "model_ns" or int(r["batch"])])
              for k in delay_fields}
    delays["command_transfer_ms"] = stats([
        (int(ipc[r["observation_id"]]["response_wall_ns"])-int(r["reply_wall_ns"]))/MS
        for r in timings])
    delays["batch_candidates"] = stats([int(r["batch"]) for r in timings if int(r["batch"])])
    delays["measurement_age_ms"] = stats([float(r["candidate_age_ms"]) for r in evidence
                                         if r["candidate_age_ms"]])
    delays["decision_to_apply_sim_ms"] = stats([int(r["since_applied_ns"])/MS +
                                                (int(r["event_time_ns"])-int(r["decision_time_ns"]))/MS
                                                for r in events if r["event"] == "applied"])
    delays["apply_to_start_sim_ms"] = stats([int(r["since_applied_ns"])/MS for r in events
                                           if r["event"] == "started"])
    delays["ho_execution_sim_ms"] = stats([int(r["since_start_ns"])/MS for r in events
                                          if r["event"] == "completed"])
    return dict(features_matched=parity(run), summary=summary, commands=len(commands),
                forecasts_used=sum(float(r["forecast_bonus_db"] or 0)>0 for r in evidence),
                predicted_candidates=sum(bool(r["predicted_delta_200_db"]) for r in evidence),
                selected_with_forecast_bonus=sum(r["selected"] == "1" and
                                                 float(r["forecast_bonus_db"] or 0)>0
                                                 for r in evidence),
                ipc_status=Counter(r["status"] for r in ipc.values()), outcomes=outcomes,
                ping_pongs=len(read(run, "ping-pong")), observation_feedback=paired,
                delivery_ratio=delivered/transmitted if transmitted else None,
                delivered=delivered, transmitted=transmitted,
                goodput_mbps=8*sum(int(r["bytes"]) for r in after)/dt/1e6,
                packet_delay_ms=stats([int(r["delay_ns"])/MS for r in after]),
                prb={key: used[key]/value for key,value in capacity.items() if value},
                delays=delays)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", nargs="+", type=Path)
    args = p.parse_args()
    print(json.dumps({run.name: summarize(run) for run in args.runs}, indent=2))
