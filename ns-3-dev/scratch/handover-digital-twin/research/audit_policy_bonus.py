"""Replay recorded observations with production Twin and ablate RF bonuses."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import groupby
import json
from pathlib import Path
import sys
from unittest.mock import patch

from long_audit import rows

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "twin"))
from state import MS, Policy, Twin
from build import parse_args


def commands(run):
    result = defaultdict(dict)
    for row in rows(run, "twin-commands"):
        result[int(row["time_ns"])][int(row["imsi"])] = (int(row["source_cell"]), int(row["target_cell"]))
    return result


def replay(run, branch, focus):
    cfg = parse_args(run)
    twin = Twin(branch, None, MS // 2**int(cfg["numerology"]),
                float(cfg["hysteresis"]), int(cfg["tttMs"])*MS)
    start = round(float(cfg["evaluationStart"])*1e9)
    expected = commands(run)
    observed = {}
    counts = Counter()
    log = []
    grid = iter(groupby(rows(run, "grid"), lambda row: int(row["time_ns"])))
    slots = iter(rows(run, "prb-slots"))
    next_slot = next(slots, None)
    original = Policy.evaluate
    contexts = {}
    shadow = {}
    first_shadow_difference = None

    def evaluate(policy, stamp, loads, bonus=None, **options):
        imsi, ue = contexts[id(policy)]
        tracked = not shadow_active and stamp >= start and (bool(ue.predictions) or imsi in focus.get(stamp, ()))
        instant = None
        prior = None
        if tracked and bonus:
            prior = deepcopy(policy)
            instant = original(deepcopy(prior), stamp, loads, {}, **options)
        outcome = original(policy, stamp, loads, bonus, **options)
        if stamp < start:
            return outcome
        if tracked and imsi in focus.get(stamp, ()):
            chosen = outcome.get("candidate_cell")
            log.append(dict(time_ns=stamp, imsi=imsi, serving=ue.serving,
                            with_bonus=outcome, without_bonus_same_ttt=instant,
                            shadow_without_rf=shadow.get(imsi), bonus=bonus,
                            raw={c: ue.measurements[c] for c in {ue.serving, chosen, *bonus} if c in ue.measurements},
                            predictions=dict(ue.predictions)))
        if instant:
            key = lambda x: x.get("candidate_cell") if x["reason"] == "trigger" else None
            counts["ue_barriers_trigger_changed_remove_all_current_bonuses"] += key(outcome) != key(instant)
            serving_power = policy.filtered[ue.serving][0]
            for cell, value in bonus.items():
                if value <= 0:
                    continue
                margin = policy.filtered[cell][0] - serving_power
                has_load = policy.settings.load_weight and ue.serving in loads and cell in loads
                score = margin + (policy.settings.load_weight*(loads[ue.serving]-loads[cell]) if has_load else 0)
                counts["positive_crossed_score_threshold"] += (
                    score <= policy.settings.hysteresis < score+value and
                    (not has_load or margin >= policy.settings.min_radio_margin))
                ablated = original(deepcopy(prior), stamp, loads,
                                   {c: v for c, v in bonus.items() if c != cell}, **options)
                counts["positive_changed_trigger_remove_one_current_bonus"] += key(ablated) != key(outcome)
                counts["positive_on_selected_trigger"] += key(outcome) == cell
        return outcome

    with patch.object(Policy, "evaluate", evaluate):
        shadow_policies = {}
        for stamp, evidence in groupby(rows(run, "twin-evidence"), lambda row: int(row["time_ns"])):
            evidence = list(evidence)
            grid_stamp, frames = next(grid)
            assert stamp == grid_stamp
            status = {int(r["imsi"]): (int(r["source_cell"]), r["connected"] == "1", r["pending"] == "1")
                      for r in evidence}
            batch = []
            while next_slot is not None and int(next_slot["time_ns"])+twin.slot_ns < stamp:
                batch.append(next_slot)
                next_slot = next(slots, None)
            candidates = twin.update(stamp, frames, batch, status)
            if stamp >= start:
                counts["candidate_observations"] += len(candidates)
            for r in evidence:
                if not r["predicted_delta_200_db"]:
                    continue
                ue = twin.ues[int(r["imsi"])]
                cell = int(r["candidate_cell"])
                future = float(r["predicted_delta_200_db"])
                ue.predictions[cell] = future
                if stamp < start:
                    continue
                counts["finite_predictions"] += 1
                if not ue.connected or ue.pending or ue.serving not in ue.measurements:
                    counts["rejected_ue_state"] += 1
                elif ue.measurements[cell][0] < -120:
                    counts["rejected_rsrp_floor"] += 1
                else:
                    margin = ue.measurements[cell][0]-ue.measurements[ue.serving][0]
                    if margin < 1:
                        counts["rejected_current_margin"] += 1
                    elif future < twin.settings.hysteresis + 6.5:
                        counts["rejected_forecast_gate"] += 1
                    else:
                        counts["bonus_calculated"] += 1
                        counts["bonus_positive"] += future > margin
                        counts["bonus_zero"] += future <= margin
                        counts["bonus_capped"] += future-margin >= 8
            # The shadow policy has its own TTT state but uses the exact observed network.
            active = {}
            previous_predictions = {}
            for imsi, ue in twin.ues.items():
                active[imsi] = (ue.policy, ue.filtered_sources)
                ue.policy, ue.filtered_sources = shadow_policies.get(imsi, (Policy(twin.settings), {}))
                previous_predictions[imsi], ue.predictions = ue.predictions, {}
            contexts.clear()
            contexts.update({id(ue.policy): (imsi, ue) for imsi, ue in twin.ues.items()})
            shadow_active = True
            shadow_decisions, shadow = twin.decide(stamp, start)
            shadow_active = False
            for imsi, ue in twin.ues.items():
                shadow_policies[imsi] = (ue.policy, ue.filtered_sources)
                ue.policy, ue.filtered_sources = active[imsi]
                ue.predictions = previous_predictions[imsi]
            contexts.clear()
            contexts.update({id(ue.policy): (imsi, ue) for imsi, ue in twin.ues.items()})
            decisions, _ = twin.decide(stamp, start)
            replayed = {imsi:(source, target) for imsi,source,target in decisions}
            if replayed != expected.get(stamp, {}):
                raise ValueError((branch, stamp, replayed, expected.get(stamp, {})))
            if decisions:
                observed[stamp] = replayed
            real, cf = set(decisions), set(shadow_decisions)
            if real != cf and first_shadow_difference is None:
                first_shadow_difference = dict(time_ns=stamp, real=sorted(real-cf), shadow=sorted(cf-real))
    assert observed == expected
    counts["unavailable_predictions"] = counts["candidate_observations"] - counts["finite_predictions"]
    return dict(counts=counts, validated_commands=sum(map(len, observed.values())), focus=log,
                first_shadow_difference=first_shadow_difference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--slide", type=Path)
    args = parser.parse_args()
    arms = {name: args.root / f"30s-{name}" for name in ("a3", "prb", "rf", "rf-prb")}
    first = {}
    focus = defaultdict(set)
    for base, forecast in (("a3", "rf"), ("prb", "rf-prb")):
        x,y = commands(arms[base]), commands(arms[forecast])
        diffs = [t for t in sorted(x.keys() | y.keys()) if x.get(t) != y.get(t)]
        if diffs:
            t = diffs[0]
            first[forecast] = dict(time_ns=t, baseline=x.get(t, {}), forecast=y.get(t, {}))
            keys = x.get(t, {}).keys() | y.get(t, {}).keys()
            for stamp in range(t-300*MS,t+61*MS,20*MS):
                focus[stamp].update(keys)
    results = {}
    for name in ("rf", "rf-prb", "prb"):
        results[name] = replay(arms[name], name, focus if name != "rf" else {})
        print(name, results[name]["counts"], flush=True)
    if args.slide:
        command = json.loads(args.slide.read_text())["slide"]["command"]
        results["a3"] = replay(arms["a3"], "a3",
                               {int(command["time_ns"]): {int(command["imsi"])}})
    with args.output.open("x") as stream:
        json.dump(dict(first=first, results=results), stream, indent=2)


if __name__ == "__main__":
    main()
