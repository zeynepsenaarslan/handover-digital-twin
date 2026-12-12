"""Live network state and batch inference using the training feature contract."""

import math
import pickle
import sys
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROJECT / "dataset"), str(PROJECT / "decision_engine")]
from build import BASE, EXTRA, LAGS, MS, candidate_features, number
from policy import Policy, Settings


@dataclass
class UeState:
    policy: Policy
    serving: int = 0
    connected: bool = False
    pending: bool = False
    position: tuple = ()
    velocity: tuple = ()
    speed: float = 0
    heading: tuple = ()
    measurements: dict = field(default_factory=dict)
    loads: dict = field(default_factory=dict)
    predictions: dict = field(default_factory=dict)
    features: dict = field(default_factory=dict)
    updated_ns: int = 0
    filtered_sources: dict = field(default_factory=dict)


def load_model(path):
    with path.open("rb") as stream:
        artifact = pickle.load(stream)
    features = artifact["features"]
    if artifact["horizon_ms"] != 200 or features not in (BASE, BASE + EXTRA):
        raise ValueError("Live model must use the 200 ms training contract")
    model = artifact["model"]
    model.predict(np.zeros((1, len(features))))
    return model, features


class Twin:
    def __init__(self, policy, artifact, slot_ns, hysteresis, ttt_ns):
        self.name = policy
        self.settings = Settings(hysteresis, ttt_ns, 0.5, 20 * MS,
                                 10.0 if policy in {"prb", "rf-prb"} else 0.0)
        self.slot_ns = slot_ns
        self.model, self.features = artifact if artifact else (None, [])
        self.history = {}
        self.ues = {}
        self.slots = deque()
        self.last_ns = 0

    def update(self, t, rows, slots, status):
        if t <= self.last_ns:
            raise ValueError("Nonmonotonic observation")
        self.last_ns = t
        self.slots.extend(slots)
        while self.slots and int(self.slots[0]["time_ns"]) < t - 100 * MS:
            self.slots.popleft()
        totals = defaultdict(lambda: [0, 0])
        for row in self.slots:
            if int(row["time_ns"]) + self.slot_ns < t:
                values = totals[int(row["bwp"]), int(row["cell"])]
                values[0] += int(row["used_prb_symbols"])
                values[1] += int(row["available_prb_symbols"])
        usage = {key: used / capacity for key, (used, capacity) in totals.items() if capacity}

        fresh = {}
        by_ue = defaultdict(dict)
        for row in rows:
            if int(row["time_ns"]) != t:
                raise ValueError("Grid does not match the observation barrier")
            imsi, bwp, cell = (int(row[key]) for key in ("imsi", "bwp", "measured_cell"))
            if bwp != 0:
                continue
            by_ue[imsi][cell] = row
            if row["has_report"] == "1":
                seen, age = int(row["report_time_ns"]), int(row["age_ns"])
                if age != t-seen or age < 0:
                    raise ValueError("Noncausal measurement timestamp")
                power = number(row["rsrp_dbm"])
                if age <= self.settings.max_age_ns and power is not None:
                    fresh[imsi, bwp, cell] = power, age / MS

        self.history[t] = fresh
        self.history = {stamp: values for stamp, values in self.history.items()
                        if stamp >= t-max(LAGS)*MS}
        candidates = []
        loads = {cell: value for (bwp, cell), value in usage.items() if bwp == 0}
        for imsi, (serving, connected, pending) in status.items():
            ue = self.ues.setdefault(imsi, UeState(Policy(self.settings)))
            ue.serving, ue.connected, ue.pending = serving, connected, pending
            ue.loads = loads
            ue.updated_ns = t
            ue.measurements = {}
            ue.predictions.clear()
            ue.features.clear()
            cells = by_ue[imsi]
            if not cells:
                continue
            example = next(iter(cells.values()))
            ue.position = tuple(float(example[k]) for k in ("x_m", "y_m", "z_m"))
            ue.velocity = tuple(float(example[k]) for k in ("vx_mps", "vy_mps", "vz_mps"))
            ue.speed = float(example["speed_mps"])
            vx, vy, _ = ue.velocity
            norm = math.hypot(vx, vy)
            ue.heading = (vx/norm, vy/norm) if norm else (0.0, 0.0)
            if int(example["serving_cell"]) != serving:
                # Keep the state view but do not mix PHY and RRC serving contexts.
                continue
            ue.measurements = {cell: (fresh[imsi, 0, cell][0],
                                     int(row["report_time_ns"])) for cell, row in cells.items()
                               if (imsi, 0, cell) in fresh}
            if (imsi, 0, serving) not in fresh or not connected:
                continue
            ranked = sorted((-fresh[imsi, 0, cell][0], cell) for cell in ue.measurements
                            if cell != serving)[:3]
            for _, cell in ranked:
                features = candidate_features(t, imsi, 0, serving, cell, cells[serving],
                                              fresh, self.history, loads)
                ue.features[cell] = features
                candidates.append(features)
        return candidates

    def predict(self, candidates):
        if self.model is None:
            return 0, 0
        complete = [row for row in candidates if all(row[key] is not None for key in self.features)]
        if not complete:
            return 0, 0
        x = np.asarray([[row[key] for key in self.features] for row in complete], dtype=float)
        started = time.monotonic_ns()
        values = self.model.predict(x)
        elapsed = time.monotonic_ns() - started
        for row, value in zip(complete, values):
            if math.isfinite(value):
                self.ues[row["imsi"]].predictions[row["candidate_cell"]] = float(value)
        return len(complete), elapsed

    def decide(self, t, start_ns):
        decisions, reasons = [], {}
        for imsi, ue in self.ues.items():
            usable = ue.connected and not ue.pending and ue.serving in ue.measurements
            if not usable:
                ue.policy.eligible_since.clear()
                ue.policy.filtered.clear()
                ue.filtered_sources.clear()
                reasons[imsi] = {"reason": "handover_pending" if ue.pending else
                                 "not_connected_or_no_serving_measurement"}
                continue
            base = ue.measurements[ue.serving][0]
            valid = {cell: (power, timestamp) for cell, (power, timestamp) in ue.measurements.items()
                     if cell == ue.serving or power >= -120}
            ue.policy.filtered = {cell: sample for cell, sample in ue.policy.filtered.items()
                                  if cell in valid}
            samples = {cell: power for cell, (power,timestamp) in valid.items()
                       if ue.filtered_sources.get(cell) != timestamp or cell not in ue.policy.filtered}
            ue.filtered_sources = {cell: timestamp for cell, (_, timestamp) in valid.items()}
            bonus = {}
            for cell, prediction in ue.predictions.items():
                if cell in valid:
                    margin = valid[cell][0] - base
                    # Require positive current margin and a forecast above a conservative margin.
                    if margin >= 1 and prediction >= self.settings.hysteresis + 6.5:
                        bonus[cell] = min(2.0, max(0.0, 0.25 * (prediction - margin)))
            if t < start_ns:
                ue.policy.observe(t, ue.serving, samples, ue.loads, {}, load_fallback=True,
                                  sample_times=ue.filtered_sources)
                ue.policy.eligible_since.clear()
                ue.policy.emitted = False
                reasons[imsi] = {"reason": "warmup"}
                continue
            evidence = ue.policy.observe(t, ue.serving, samples, ue.loads, bonus, load_fallback=True,
                                         sample_times=ue.filtered_sources)
            candidate = evidence.get("candidate_cell")
            evidence["forecast_bonus_db"] = bonus.get(candidate, 0)
            reasons[imsi] = evidence
            if evidence["reason"] == "trigger":
                decisions.append((imsi, ue.serving, candidate))
        return decisions, reasons
