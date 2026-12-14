"""Experimental guarded handover adapter for the existing live twin.

The original policy implementation and runner remain unchanged. Calibration is
supplied separately and must come from validation groups, never the test run.
"""
import argparse
import csv
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "twin"))
import run as live
from state import Twin, MS


class GuardedTwin(Twin):
    """Bound the load term and gate commands using a calibrated upper bound."""

    def __init__(self, policy, artifact, slot_ns, hysteresis, ttt_ns):
        super().__init__(policy, artifact, slot_ns, hysteresis, ttt_ns)
        self.settings = replace(self.settings, load_weight=2.0, min_radio_margin=1.0)
        self.previous_serving = {}
        self.last_transition = {}
        self.deferred_since = {}

    def decide(self, t, start_ns):
        for imsi, ue in self.ues.items():
            old = self.previous_serving.get(imsi)
            if old and ue.serving and old != ue.serving:
                self.last_transition[imsi] = (old, ue.serving, t)
            if ue.serving:
                self.previous_serving[imsi] = ue.serving

        # Preserve batch forecasts for validation, while keeping them out of the
        # original additive RF bonus. The new guard is a separate mechanism.
        predictions = {imsi: ue.predictions for imsi, ue in self.ues.items()}
        for ue in self.ues.values():
            ue.predictions = {}
        decisions, reasons = super().decide(t, start_ns)
        for imsi, ue in self.ues.items():
            ue.predictions = predictions[imsi]

        accepted = []
        for imsi, source, target in decisions:
            ue = self.ues[imsi]
            serving = ue.measurements[source][0]
            candidate = ue.measurements[target][0]
            forecast = ue.predictions.get(target)
            key = (imsi, source, target)
            reverse = self.last_transition.get(imsi)
            recent_reverse = bool(reverse and reverse[:2] == (target, source)
                                  and t - reverse[2] < 500 * MS)
            # The threshold is an experimental conservative bypass, not an RLF detector.
            safety_bypass = serving < -95 or candidate - serving >= 10
            upper = None if forecast is None or self.quantile is None else forecast + self.quantile
            risk = upper is not None and math.isfinite(upper) and upper < 0
            first = self.deferred_since.setdefault(key, t) if (risk or recent_reverse) else t
            within_limit = t - first < 500 * MS
            if not safety_bypass and within_limit and (risk or recent_reverse):
                ue.policy.emitted = False
                reasons[imsi]["reason"] = "defer_reversal" if recent_reverse else "defer_forecast"
                guard_reason = reasons[imsi]["reason"]
            else:
                accepted.append((imsi, source, target))
                reasons[imsi]["reason"] = "trigger"
                self.deferred_since.pop(key, None)
                if safety_bypass:
                    guard_reason = "connectivity_safety_bypass"
                elif not within_limit:
                    guard_reason = "maximum_defer_elapsed"
                elif upper is None:
                    guard_reason = "forecast_unavailable_fallback"
                else:
                    guard_reason = "forecast_upper_bound_pass"
            log = self.output / "guard-decisions.csv"
            new_log = not log.exists()
            with log.open("a", newline="") as stream:
                writer = csv.writer(stream)
                if new_log:
                    writer.writerow(["time_ns", "imsi", "source_cell", "target_cell",
                                     "serving_dbm", "candidate_dbm", "serving_age_ms",
                                     "candidate_age_ms", "serving_prb", "target_prb",
                                     "forecast_db", "upper_db", "recent_reverse",
                                     "safety_bypass", "outcome", "guard_reason"])
                writer.writerow([
                    t, imsi, source, target, serving, candidate,
                    (t - ue.measurements[source][1]) / MS,
                    (t - ue.measurements[target][1]) / MS,
                    ue.loads.get(source), ue.loads.get(target), forecast, upper,
                    int(recent_reverse), int(safety_bypass), reasons[imsi]["reason"], guard_reason])
        return accepted, reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--delay-ms", type=int, choices=(0, 100, 200), required=True)
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--horizon-plan", type=Path,
                        help="Explicit forecast plan derived from recorded protocol timing")
    args = parser.parse_args()
    plan = json.loads(args.horizon_plan.read_text()) if args.horizon_plan else None
    horizon = plan["selected_model_horizon_ms"] if plan else (args.delay_ms or None)
    if plan and (horizon is None or plan["expected_application_delay_sim_ms"] != args.delay_ms):
        parser.error("protocol horizon is unsupported or the application delay differs")
    if horizon and not args.calibration:
        parser.error("a validation-only calibration file is required for forecast validation")
    calibration = json.loads(args.calibration.read_text()) if args.calibration else {}
    if horizon and int(calibration["horizon_ms"]) != horizon:
        parser.error("forecast horizon must match the calibrated model")
    GuardedTwin.quantile = calibration.get("upper_residual_q95_db") if horizon else None
    GuardedTwin.output = args.output.resolve()
    original_loader = live.load_model

    def load_matching_model(path):
        if horizon in (None, 200):
            return original_loader(path)
        import pickle
        from build import BASE, EXTRA
        with path.open("rb") as stream:
            artifact = pickle.load(stream)
        if artifact["horizon_ms"] != horizon or artifact["features"] not in (BASE, BASE + EXTRA):
            raise ValueError("Forecast artifact does not match horizon and feature contract")
        return artifact["model"], artifact["features"]

    live.Twin = GuardedTwin
    live.load_model = load_matching_model
    live.run(args.output, "rf-prb", args.model,
             args.scenario + f" --twinDelayMs={args.delay_ms}")
    recorded_horizon = horizon or 200
    if recorded_horizon != 200:
        from label_forecast_trace_experiment import copy_with_horizon
        copy_with_horizon(args.output / "twin-evidence.csv",
                          args.output / "twin-evidence-corrected-horizon.csv", int(recorded_horizon))
    (args.output / "guarded-settings.json").write_text(json.dumps({
        "delay_ms": args.delay_ms, "calibration": calibration,
        "forecast_horizon_ms": horizon, "protocol_horizon_plan": plan,
        "legacy_evidence_column_actual_horizon_ms": recorded_horizon,
        "load_weight": 2.0, "min_radio_margin_db": 1.0,
        "serving_safety_bypass_dbm": -95, "strong_margin_bypass_db": 10,
        "max_defer_ms": 500, "reverse_window_ms": 500,
        "forecast_reference": "decision_barrier", "rf_additive_bonus": False,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
