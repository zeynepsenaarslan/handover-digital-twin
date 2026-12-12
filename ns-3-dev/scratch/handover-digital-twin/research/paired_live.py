"""Compare matched live runs and retain RF-related decision divergences."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from long_audit import rows


def route_digest(run):
    digest = hashlib.sha256()
    for row in rows(run, "grid"):
        if row["measured_cell"] == "1":
            digest.update(("\t".join(row[k] for k in ("time_ns", "imsi", "x_m", "y_m", "vx_mps",
                                                       "vy_mps")) + "\n").encode())
    return digest.hexdigest()


def compare(root, runs, label, start_ns, metrics_dirs=None):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    digests = {policy: route_digest(run) for policy, run in runs.items()}
    if len(set(digests.values())) != 1:
        raise ValueError("Mobility trajectories differ across arms")
    decisions = {}
    for policy, run in runs.items():
        evidence = {(row["observation_id"], row["imsi"], row["candidate_cell"]): row
                    for row in rows(run, "twin-evidence") if row["selected"] == "1"}
        decisions[policy] = {(int(row["time_ns"]), row["imsi"]): {
            **row, "evidence": evidence[(row["observation_id"], row["imsi"], row["target_cell"])]
        } for row in rows(run, "twin-commands") if int(row["time_ns"]) >= start_ns}
    comparison = {}
    for base, rf in (("a3", "rf"), ("prb", "rf-prb")):
        changes = []
        diverged_ues = set()
        for key in sorted(decisions[base].keys() | decisions[rf].keys()):
            before, after = (decisions[policy].get(key) for policy in (base, rf))
            identity = ("source_cell", "target_cell")
            if before and after and all(before[k] == after[k] for k in identity):
                continue
            category = ("both_differ" if before and after else
                        "baseline_only" if before else "forecast_only")
            changes.append(dict(time_ns=key[0], imsi=key[1], baseline=before, forecast=after,
                                category=category, first_difference_for_ue=key[1] not in diverged_ues))
            diverged_ues.add(key[1])
        comparison[rf] = {"baseline": base, "changed_time_ue_slots": len(changes),
                          "ues_with_changed_commands": len(diverged_ues),
                          "forecast_selected_with_bonus": sum(
                              float(row["evidence"]["forecast_bonus_db"] or 0) > 0
                              for row in decisions[rf].values()), "differences": changes}
    result = dict(route_sha256=next(iter(digests.values())), comparisons=comparison)
    metrics_dirs = metrics_dirs or runs
    if all((run / "validated.json").is_file() for run in metrics_dirs.values()):
        metrics = {policy: json.loads((run / "validated.json").read_text())
                   for policy, run in metrics_dirs.items()}
        result["metrics"] = metrics
        fig, axes = plt.subplots(2, 2, layout="constrained", figsize=(9, 6))
        for axis, field, title in zip(axes.flat,
                                      ("successes", "evaluation_goodput_mbps", "packet_delay_ms",
                                       "allocated_prb_ratio_by_cell"),
                                      ("Completed handovers", "Goodput (Mbit/s)",
                                       "Packet delay p95 (ms)", "Peak cell PRB allocation (%)")):
            data = [item[field] for item in metrics.values()]
            if field == "packet_delay_ms":
                data = [item["p95"] if item else float("nan") for item in data]
            if field == "allocated_prb_ratio_by_cell":
                data = [100*max(item.values()) for item in data]
            axis.bar(metrics.keys(), data)
            axis.set_ylabel(title)
        fig.savefig(root / f"paired-{label}.pdf")
        plt.close(fig)
    with (root / f"paired-{label}.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("duration", type=int)
    parser.add_argument("--historical", type=Path)
    parser.add_argument("--historical-metrics", type=Path)
    args = parser.parse_args()
    policies = ("a3", "prb", "rf", "rf-prb")
    if args.historical:
        compare(args.root, {p: args.historical / (p if p != "rf-prb" else "rf-prb-final")
                            for p in policies}, "historical", 120_000_000,
                {p: args.historical_metrics / p for p in policies} if args.historical_metrics else None)
    else:
        compare(args.root, {p: args.root / f"{args.duration}s-{p}" for p in policies},
                f"{args.duration}s", 2_000_000_000)
