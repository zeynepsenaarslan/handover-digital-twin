"""Summarize a completed live run with bounded PHY/PRB trace memory."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from math import cos, sin
from pathlib import Path
from statistics import median, quantiles


def rows(run, name):
    with (run / (name + ".csv")).open(newline="") as stream:
        yield from csv.DictReader(stream)


def distribution(values):
    if not values:
        return None
    return {"n": len(values), "median": median(values),
            "p95": quantiles(values, n=100, method="inclusive")[94] if len(values) > 1 else values[0]}


def audit(run, output):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    settings = dict(line.removeprefix("--").split("=", 1)
                    for line in (run / "arguments.txt").read_text().splitlines() if "=" in line)
    start = round(float(settings["evaluationStart"]) * 1e9)
    end = round(float(settings["duration"]) * 1e9)
    cells = list(rows(run, "cells"))
    status = Counter()
    barriers = set()
    for row in rows(run, "twin-ipc"):
        time = int(row["time_ns"])
        assert time not in barriers
        barriers.add(time)
        status[row["status"]] += 1
    assert (run / "twin-run.json").is_file()
    # Simulator stop can precede the barrier at the exact right endpoint.
    assert set(range(20_000_000, end, 20_000_000)) <= barriers
    assert set(status) == {"ok"}, status
    commands = {row["decision_id"]: row for row in rows(run, "twin-commands")}
    events = defaultdict(list)
    for row in rows(run, "external-handover-events"):
        assert row["decision_id"] in commands
        events[row["decision_id"]].append(row)
    assert commands.keys() == events.keys()
    outcomes = Counter()
    commands_with_failure_trace = 0
    for decision, group in events.items():
        command = commands[decision]
        if start <= int(command["time_ns"]) < end:
            commands_with_failure_trace += any(
                event["event"] in {"failed", "failure_observed_at_stop", "gnb_failure"}
                for event in group)
        for event in group:
            assert all(event[key] == command[key] for key in ("imsi", "source_cell", "target_cell"))
            assert int(event["event_time_ns"]) >= int(command["time_ns"])
            if start <= int(command["time_ns"]) < end:
                outcomes[event["event"]] += 1

    connections = list(rows(run, "connections"))
    first_connection = {}
    for row in connections:
        first_connection.setdefault(row["imsi"], int(row["time_ns"]))
    summary, = rows(run, "summary")
    switches = list(rows(run, "handover-success"))
    previous = {}
    short = 0
    for row in rows(run, "handover-duration"):
        imsi, time = row["imsi"], int(row["end_ns"])
        if imsi in previous:
            entered_at, entered_cell = previous[imsi]
            if entered_cell == row["source_cell"] and start <= entered_at <= time <= entered_at + 1_000_000_000:
                short += 1
        previous[imsi] = time, row["target_cell"]

    cell_geometry = [(int(row["cell"]), int(row["site"]), float(row["x_m"]) - cos(float(row["bearing_rad"])),
                      float(row["y_m"]) - sin(float(row["bearing_rad"])), float(row["bearing_rad"]))
                     for row in cells]
    positions, ue_site, route_distance = {}, {}, defaultdict(float)
    boundaries = Counter()
    for row in rows(run, "grid"):
        time, ue = int(row["time_ns"]), row["imsi"]
        if row["measured_cell"] != cells[0]["cell"] or not start <= time < end:
            continue
        x, y = float(row["x_m"]), float(row["y_m"])
        site = min((round((x-gx)**2 + (y-gy)**2, 4), site)
                   for _, site, gx, gy, _ in cell_geometry)[1]
        if ue in positions:
            px, py = positions[ue]
            route_distance[ue] += ((x-px)**2 + (y-py)**2)**0.5
            if ue_site[ue] != site:
                boundaries[ue] += 1
        positions[ue], ue_site[ue] = (x, y), site

    los = Counter()
    previous_los = {}
    los_changes = 0
    geometry = run / "los-state.csv"
    if geometry.is_file():
        for row in rows(run, "los-state"):
            if not start <= int(row["time_ns"]) < end:
                continue
            key = row["imsi"], row["cell"]
            condition = row["condition"]
            los[condition] += 1
            if key in previous_los and previous_los[key] != condition:
                los_changes += 1
            previous_los[key] = condition
    usage = defaultdict(lambda: [0, 0])
    for row in rows(run, "prb-slots"):
        if start <= int(row["time_ns"]) < end:
            usage[row["cell"]][0] += int(row["used_prb_symbols"])
            usage[row["cell"]][1] += int(row["available_prb_symbols"])
    prb = {cell: a/b for cell, (a, b) in usage.items() if b}
    delay, bins = [], Counter()
    for row in rows(run, "packet-rx"):
        time = int(row["rx_time_ns"])
        if start <= time < end and row["duplicate"] == "0":
            delay.append(int(row["delay_ns"]) / 1e6)
            bins[(time-start)//1_000_000_000] += int(row["bytes"])
    qos = list(rows(run, "qos"))
    timing = defaultdict(list)
    for row in rows(run, "twin-python-timing"):
        if start <= int(row["time_ns"]) < end:
            for field in ("observation_transfer_ns", "feature_ns", "model_ns", "decision_ns"):
                if field != "model_ns" or int(row["batch"]):
                    timing[field.removesuffix("_ns") + "_ms"].append(int(row[field])/1e6)
    replies = {int(row["observation_id"]): int(row["reply_wall_ns"])
               for row in rows(run, "twin-python-timing")}
    for row in rows(run, "twin-ipc"):
        obs, received = int(row["observation_id"]), int(row["response_wall_ns"])
        if start <= int(row["time_ns"]) < end and obs in replies:
            timing["response_transfer_ms"].append((received-replies[obs])/1e6)
    for row in rows(run, "twin-evidence"):
        if start <= int(row["time_ns"]) < end and row["selected"] == "1":
            for field in ("serving_age_ms", "candidate_age_ms"):
                if row[field]:
                    timing[field].append(float(row[field]))
    for group in events.values():
        for row in group:
            if start <= int(row["decision_time_ns"]) < end:
                if row["event"] == "applied":
                    timing["scheduled_application_sim_ms"].append(
                        (int(row["event_time_ns"])-int(row["decision_time_ns"]))/1e6)
                if row["event"] == "completed" and row["since_start_ns"]:
                    timing["handover_sim_ms"].append(int(row["since_start_ns"])/1e6)
    fig, axes = plt.subplots(2, 1, layout="constrained", figsize=(9, 6))
    seconds = list(range((end-start+999_999_999)//1_000_000_000))
    widths = [min(1, (end-start)/1e9 - i) for i in seconds]
    axes[0].plot([start/1e9 + i + width/2 for i, width in zip(seconds, widths)],
                 [bins[i]*8/(1e6*width) for i, width in zip(seconds, widths)], marker=".")
    axes[0].set(xlabel="Simulation time (s)", ylabel="Delivered traffic (Mbit/s)")
    axes[1].bar(prb.keys(), [100*v for v in prb.values()])
    axes[1].set(xlabel="Cell", ylabel="Allocated PRB-symbols (%)")
    fig.savefig(output / "performance.pdf")
    plt.close(fig)
    return dict(eval_start_s=start/1e9, duration_s=end/1e9, ipc=dict(status), commands=len(commands),
                external_events=dict(outcomes), commands_with_failure_trace=commands_with_failure_trace,
                connected_ues=len(first_connection),
                connected_before_eval=sum(time < start for time in first_connection.values()),
                first_connection_latest_sim_ms=max(first_connection.values(), default=0)/1e6,
                simulator_resource_summary=summary,
                starts=sum(start <= int(row["time_ns"]) < end for row in rows(run, "handover-start")),
                successes=sum(start <= int(row["time_ns"]) < end for row in switches),
                ue_failure_events=sum(start <= int(row["time_ns"]) < end for row in rows(run, "handover-error")),
                ping_pongs=sum(start <= int(row["outbound_end_ns"]) <= int(row["return_end_ns"]) < end
                               for row in rows(run, "ping-pong")),
                observed_completed_stays_le_1s=short, stays_right_censored_at_stop=sum(
                    time >= max(start, end-1_000_000_000) for time, _ in previous.values()),
                nearest_site_crossings=sum(boundaries.values()), ues_crossing=len(boundaries),
                geometric_los_samples=los, geometric_los_transitions=los_changes,
                route_length_m=distribution(list(route_distance.values())),
                evaluation_goodput_mbps=sum(bins.values())*8e3/(end-start),
                packet_delay_ms=distribution(delay), allocated_prb_ratio_by_cell=prb,
                total_tx_packets=sum(int(row["tx_packets"]) for row in qos),
                total_undelivered_at_stop=sum(int(row["undelivered_packets"]) for row in qos),
                timing={key: distribution(value) for key, value in timing.items()},
                run_file_bytes=sum(path.stat().st_size for path in run.iterdir() if path.is_file()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    destination = args.output or args.run
    if args.output:
        destination.mkdir()
    if (destination / "validated.json").exists():
        raise FileExistsError(destination / "validated.json")
    report = audit(args.run, destination)
    with (destination / "validated.json").open("x") as output:
        json.dump(report, output, indent=2)
        output.write("\n")
