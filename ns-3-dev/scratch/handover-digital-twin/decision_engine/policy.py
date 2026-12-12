"""Causal handover policy shared by CSV and future live observation adapters."""

from dataclasses import dataclass, field
from math import isfinite


@dataclass(frozen=True)
class Settings:
    hysteresis: float
    ttt_ns: int
    alpha: float
    max_age_ns: int
    load_weight: float = 0.0
    min_radio_margin: float = -3.0


@dataclass
class Policy:
    settings: Settings
    serving: int = 0
    filtered: dict = field(default_factory=dict)
    eligible_since: dict = field(default_factory=dict)
    emitted: bool = False
    previous_ns: int | None = None

    def deadline(self):
        if self.eligible_since and not self.emitted:
            return min(self.eligible_since.values()) + self.settings.ttt_ns
        return None

    def observe(self, time, serving, samples, loads, bonus=None, *, load_fallback=False, sample_times=None):
        """Consume one report batch and return a reason plus optional target evidence."""
        cfg = self.settings
        if self.serving != serving:
            self.eligible_since.clear()
            self.emitted = False
            self.serving = serving
        if self.previous_ns is not None and time - self.previous_ns > cfg.max_age_ns:
            self.eligible_since.clear()
        self.previous_ns = time

        for cell, raw in samples.items():
            if not isfinite(raw):
                continue
            sample_time = sample_times[cell] if sample_times is not None else time
            old, observed = self.filtered.get(cell, (raw, sample_time))
            if sample_time - observed > cfg.max_age_ns:
                old = raw
            self.filtered[cell] = (old + cfg.alpha * (raw - old), sample_time)

        return self.evaluate(time, loads, bonus, load_fallback=load_fallback)

    def evaluate(self, time, loads, bonus=None, *, load_fallback=False):
        """Check an observation or timer expiry using only cached evidence."""
        cfg = self.settings
        serving = self.serving
        fresh = {cell: (power, time - seen)
                 for cell, (power, seen) in self.filtered.items()
                 if time - seen <= cfg.max_age_ns}
        if serving not in fresh or not serving:
            self.eligible_since.clear()
            return {"reason": "serving_measurement_missing_or_stale"}
        base, base_age = fresh[serving]
        if cfg.load_weight and serving not in loads and not load_fallback:
            self.eligible_since.clear()
            return {"reason": "serving_load_missing"}

        candidates = []
        for cell, (power, age) in fresh.items():
            with_load = bool(cfg.load_weight and serving in loads and cell in loads)
            if cell == serving or (cfg.load_weight and not with_load and not load_fallback):
                continue
            margin = power - base
            score = margin + (cfg.load_weight * (loads[serving] - loads[cell]) if with_load else 0)
            score += (bonus or {}).get(cell, 0)
            eligible = score > cfg.hysteresis and (not with_load or margin >= cfg.min_radio_margin)
            candidates.append((eligible, score, -cell, margin, power, age))

        eligible_cells = {-item[2] for item in candidates if item[0]}
        self.eligible_since = {cell: self.eligible_since.get(cell, time) for cell in eligible_cells}
        if not candidates:
            return {"reason": "no_fresh_candidate_with_required_inputs"}
        ready = [item for item in candidates if item[0] and
                 time - self.eligible_since[-item[2]] >= cfg.ttt_ns]
        eligible, score, neg_cell, margin, power, age = max(ready or candidates)
        cell = -neg_cell
        elapsed = time - self.eligible_since[cell] if eligible else None
        reason = ("epoch_already_emitted" if self.emitted else "trigger" if ready else
                  "ttt_wait" if eligible else "below_threshold_or_radio_floor")
        self.emitted |= reason == "trigger"
        return {"reason": reason, "candidate_cell": cell, "serving_rsrp_dbm": base,
                "candidate_rsrp_dbm": power, "serving_age_ns": base_age, "candidate_age_ns": age,
                "margin_db": margin, "score": score, "eligible_ns": elapsed,
                "serving_load": loads.get(serving), "candidate_load": loads.get(cell)}
