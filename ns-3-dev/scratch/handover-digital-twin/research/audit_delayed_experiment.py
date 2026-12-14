"""Audit delayed live commands without treating stop-censored commands as failures."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from statistics import mean, median


def iter_rows(run, name):
    with (run / (name + ".csv")).open(newline="") as stream:
        yield from csv.DictReader(stream)


def rows(run, name):
    return list(iter_rows(run, name))


def audit(run):
    config = dict(line.removeprefix("--").split("=", 1)
                  for line in (run / "arguments.txt").read_text().splitlines() if "=" in line)
    start = round(float(config["evaluationStart"]) * 1e9)
    stop = round(float(config["duration"]) * 1e9)
    ipc = rows(run, "twin-ipc")
    status = Counter(r["status"] for r in ipc)
    observed = {int(r["time_ns"]) for r in ipc}
    if len(observed) != len(ipc) or not set(range(20_000_000, stop, 20_000_000)) <= observed:
        raise ValueError("Missing or duplicate decision barrier")
    if set(status) - {"ok", "beyond_stop"}:
        raise ValueError(f"IPC failure requires investigation: {status}")
    commands = {r["decision_id"]: r for r in rows(run, "twin-commands")}
    outcomes = Counter()
    events = rows(run, "external-handover-events")
    for event in events:
        command = commands[event["decision_id"]]
        if any(event[k] != command[k] for k in ("imsi", "source_cell", "target_cell")):
            raise ValueError("Command and event identity mismatch")
        if start <= int(command["time_ns"]) < stop:
            outcomes[event["event"]] += 1
    delays, received_bytes, receive_gaps, last_receive = [], 0, [], {}
    for row in iter_rows(run, "packet-rx"):
        if start <= int(row["rx_time_ns"]) < stop and row["duplicate"] == "0":
            delays.append(int(row["delay_ns"]) / 1e6)
            received_bytes += int(row["bytes"])
            stream = (row["imsi"], row["direction"])
            received_at = int(row["rx_time_ns"])
            if stream in last_receive:
                if received_at < last_receive[stream]:
                    raise ValueError("Packet receive trace is not time ordered")
                receive_gaps.append((received_at-last_receive[stream]) / 1e6)
            last_receive[stream] = received_at
    delays.sort()
    p95 = delays[round(.95 * (len(delays)-1))] if delays else None
    used, available = 0, 0
    for row in iter_rows(run, "prb-slots"):
        if start <= int(row["time_ns"]) < stop:
            used += int(row["used_prb_symbols"])
            available += int(row["available_prb_symbols"])
    qos = rows(run, "qos")
    tx = sum(int(r["tx_packets"]) for r in qos)
    rx = sum(int(r["unique_rx_packets"]) for r in qos)
    summary = rows(run, "summary")[0]
    timing = {name: [] for name in ("observation_transfer_ns", "feature_ns", "model_ns", "decision_ns")}
    replies = {}
    with (run / "twin-python-timing.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if start <= int(row["time_ns"]) < stop:
                replies[row["observation_id"]] = int(row["reply_wall_ns"])
                for name in timing:
                    if name != "model_ns" or int(row["batch"]):
                        timing[name].append(int(row[name]) / 1e6)
    def stats(values):
        values.sort()
        return ({"count": len(values), "p50_ms": median(values),
                 "p95_ms": values[round(.95 * (len(values)-1))]} if values else None)
    timing_summary = {name.removesuffix("_ns") + "_ms": stats(values)
                      for name, values in timing.items()}
    timing_summary["decision_to_scheduled_application_sim_ms"] = stats([
        (int(r["apply_time_ns"])-int(r["time_ns"])) / 1e6
        for r in commands.values() if start <= int(r["time_ns"]) < stop])
    timing_summary["command_transfer_wall_ms"] = stats([
        (int(r["response_wall_ns"])-replies[r["observation_id"]]) / 1e6
        for r in ipc if r["observation_id"] in replies and r["status"] in {"ok", "beyond_stop"}])
    timing_summary["handover_execution_sim_ms"] = stats([
        int(r["since_start_ns"]) / 1e6 for r in events
        if r["event"] == "completed" and r["since_start_ns"]
        and start <= int(r["decision_time_ns"]) < stop])
    ages = []
    with (run / "twin-evidence.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if (start <= int(row["time_ns"]) < stop and row["selected"] == "1"
                    and row["candidate_age_ms"]):
                ages.append(float(row["candidate_age_ms"]))
    timing_summary["candidate_measurement_age_sim_ms"] = stats(ages)
    return {"run": str(run.resolve()), "evaluation_start_s": start / 1e9,
            "stop_s": stop / 1e9, "ipc_status": dict(status),
            "commands": len(commands), "external_events": dict(outcomes),
            "completed_handover": sum(start <= int(r["time_ns"]) < stop
                                      for r in rows(run, "handover-success")),
            "failure_traces": sum(start <= int(r["time_ns"]) < stop
                                  for r in rows(run, "handover-error")),
            "ping_pong": sum(start <= int(r["return_end_ns"]) < stop
                             for r in rows(run, "ping-pong")),
            "goodput_mbps": received_bytes*8e3/(stop-start),
            "packet_delay_mean_ms": mean(delays) if delays else None,
            "packet_delay_p95_ms": p95, "received_packets_eval": len(delays),
            "rx_gap_ge_100ms_count": sum(gap >= 100 for gap in receive_gaps),
            "rx_gap_max_ms": max(receive_gaps) if receive_gaps else None,
            "rx_gap_note": "between observed packets, censored at window edges; not an RLF or interruption attribution",
            "total_flow_tx": tx, "total_flow_rx": rx,
            "whole_run_delivery_ratio": rx/tx if tx else None,
            "prb_symbol_allocation_ratio": used/available if available else None,
            "wall_seconds": float(summary["wall_seconds"]),
            "peak_rss_kib": int(summary["peak_rss_kib"]),
            "timing": timing_summary,
            "flow_end_note": "undelivered includes packets in flight or queued at stop"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x") as output:
        json.dump(audit(args.run), output, indent=2)
        output.write("\n")
