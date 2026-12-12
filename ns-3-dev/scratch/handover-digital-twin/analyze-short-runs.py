#!/usr/bin/env python3
"""Check and summarize the building, attenuation, attachment and load experiments."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from math import isclose
from pathlib import Path
from statistics import median


def rows(directory, name):
    """Read events from one output file."""
    with (directory / (name + ".csv")).open(newline="") as source:
        yield from csv.DictReader(source)


def settings(directory):
    """Read the saved configuration."""
    return dict(line[2:].split("=", 1)
                for line in (directory / "arguments.txt").read_text().splitlines())


def first_connections(directory):
    """Return the establishments that define the initial serving cells."""
    result = {}
    for row in rows(directory, "connections"):
        result.setdefault(row["imsi"], row)
    return result


def stationary_handovers(directory):
    """Match first stationary handovers to initial scores, PHY history and RRC reports."""
    config = settings(directory)
    stationary_end = round(float(config["stationarySeconds"]) * 1e9)
    connections = first_connections(directory)
    phy = defaultdict(lambda: defaultdict(dict))
    for row in rows(directory, "measurements"):
        time = int(row["time_ns"])
        if time < stationary_end:
            phy[row["imsi"]][time][row["measured_cell"]] = float(row["rsrp_dbm"])
    rrc = defaultdict(dict)
    for row in rows(directory, "rrc-measurements"):
        time = int(row["time_ns"])
        if time < stationary_end:
            key = (row["imsi"], row["serving_cell"], row["rnti"], time)
            rrc[key][row["measured_cell"]] = float(row["rsrp_dbm_encoded"])
    scores = {(r["imsi"], r["cell"]): float(r["selection_score_db"])
              for r in rows(directory, "initial-candidates") if r["selection_score_db"]}
    starts = list(rows(directory, "handover-start"))
    results = []
    seen = set()
    for event in starts:
        imsi, source, target = (event[k] for k in ("imsi", "source_cell", "target_cell"))
        time = int(event["time_ns"])
        if time >= stationary_end or imsi in seen:
            continue
        seen.add(imsi)
        connection = connections[imsi]
        if connection["cell"] != source:
            raise ValueError(f"Unexpected first handover source for {imsi}")
        initial_time = int(connection["time_ns"])
        eligible = None
        filtered = {}
        phy_first = phy_last = None
        for ts, cells in sorted(phy[imsi].items()):
            if ts > time:
                break
            for cell, dbm in cells.items():
                filtered[cell] = (filtered[cell] + dbm) / 2 if (
                    cell in filtered and ts >= initial_time) else dbm
            if ts >= initial_time and source in cells and target in cells:
                phy_last = cells[target] - cells[source]
                if phy_first is None:
                    phy_first = phy_last
                gap = filtered[target] - filtered[source]
                eligible = (eligible if eligible is not None else ts) if (
                    gap > float(config["hysteresis"])) else None

        matching = [(key[3], report) for key, report in rrc.items()
                    if key[:3] == (imsi, source, event["rnti"]) and key[3] <= time
                    and source in report and target in report]
        report_time, report = max(matching, key=lambda match: match[0]) if matching else (None, {})
        results.append({
            "imsi": imsi,
            "source": source,
            "target": target,
            "start_ms": time / 1e6,
            "score_gap_db": scores[imsi, target] - scores[imsi, source],
            "first_phy_gap_db": phy_first,
            "last_phy_gap_db": phy_last,
            "report_to_handover_ns": time - report_time if report_time is not None else None,
            "reported_gap_db": (report[target] - report[source]
                                if source in report and target in report else None),
            "reconstructed_entry_to_start_ms": (time - eligible) / 1e6
            if eligible is not None else None,
        })
    return {
        "stationary_starts": sum(int(r["time_ns"]) < stationary_end for r in starts),
        "moving_starts": sum(int(r["time_ns"]) >= stationary_end for r in starts),
        "first_stationary_events": results,
    }


def paired(base, seed):
    """Compare initial candidate values and trajectory grids before analyzing handovers."""
    candidates, trajectories, diagnostics = [], [], {}
    for mode in ("matched-closest", "score"):
        directory = base / f"seed-{seed}-{mode}"
        source = list(rows(directory, "initial-candidates"))
        initial = {r["imsi"]: r["cell"] for r in source if r["selected"] == "1"}
        assert initial == {imsi: r["cell"] for imsi, r in first_connections(directory).items()}
        candidates.append([{k: v for k, v in r.items() if k != "selected"} for r in source])
        trajectories.append({(r["imsi"], r["time_ns"]): tuple(float(r[k]) for k in ("x_m", "y_m"))
                             for r in rows(directory, "grid")})
        diagnostics[mode] = stationary_handovers(directory)
    assert candidates[0] == candidates[1]
    assert trajectories[0].keys() == trajectories[1].keys()
    for key, position in trajectories[0].items():
        assert all(isclose(a, b, abs_tol=1e-7) for a, b in zip(position, trajectories[1][key]))
    diagnostics["different_choices"] = sum(r["closest"] == "1" and r["strongest"] == "0"
                                          for r in candidates[0])
    return diagnostics


def channel_checks(base):
    """Validate a geometry-induced transition and the controlled 12 dB plateau."""
    geometry = base / "buildings"
    config = settings(geometry)
    samples = list(rows(geometry, "los-state"))
    expected = (round(float(config["duration"]) * 1000) // int(config["gridMs"])
                * int(config["ues"]) * int(config["sites"]))
    assert expected == len(samples)
    states = defaultdict(set)
    previous = {}
    transitions = Counter()
    for r in samples:
        key = r["imsi"], r["cell"]
        state = r["condition"]
        states[key].add(state)
        if key in previous and previous[key] != state:
            transitions[f"{previous[key]}->{state}"] += 1
        previous[key] = state
    assert transitions, "No moving-UE building transitions"
    raw = base / "attenuation"
    start, end = list(rows(raw, "attenuation-events"))
    plateau = [[], [], []]
    for r in rows(raw, "measurements"):
        t = int(r["time_ns"])
        if r["imsi"] != start["imsi"] or r["measured_cell"] != start["cell"] or t >= 900_000_000:
            continue
        period = 0 if t <= 280_000_000 else 1 if 320_000_000 <= t <= 680_000_000 else (
            2 if 720_000_000 <= t else None)
        if period is not None:
            plateau[period].append(float(r["rsrp_dbm"]))
    levels = list(map(median, plateau))
    assert isclose(levels[0] - levels[1], float(start["extra_loss_db"]), abs_tol=0.05)
    assert isclose(levels[0], levels[2], abs_tol=0.05)
    assert float(end["extra_loss_db"]) == 0
    return {"geometry_samples": len(samples), "geometry_transitions": transitions,
            "links_with_both_states": sum(len(s) == 2 for s in states.values()),
            "plateau_rsrp_dbm": levels}


def load(directory):
    """Aggregate PRB use after 200 ms and report accepted and delivered UDP bytes."""
    by_cell = defaultdict(lambda: [0, 0])
    for row in rows(directory, "prb-slots"):
        if int(row["time_ns"]) >= 200_000_000:
            total = by_cell[row["cell"]]
            total[0] += int(row["used_prb_symbols"])
            total[1] += int(row["available_prb_symbols"])
    flows = list(rows(directory, "traffic"))
    tx, rx = (sum(int(r[field]) for r in flows) for field in ("tx_bytes", "rx_bytes"))
    return {"weighted_pct": 100 * sum(a for a, _ in by_cell.values()) /
            sum(b for _, b in by_cell.values()),
            "by_cell_pct": {cell: 100 * a / b for cell, (a, b) in by_cell.items()},
            "initial_ues_per_cell": Counter(r["cell"] for r in first_connections(directory).values()),
            "tx_bytes": tx, "rx_bytes": rx}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    base = args.directory
    print(json.dumps({
        "paired": {seed: paired(base, seed) for seed in (2, 3)},
        "channel": channel_checks(base),
        "traffic": {name: load(base / name)
                    for name in ("low", "medium", "high", "medium-10mhz")},
    }, indent=2))
