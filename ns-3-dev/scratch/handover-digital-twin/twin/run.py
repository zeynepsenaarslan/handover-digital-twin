"""Run ns-3 with a synchronous, one-exchange-per-grid Unix socket twin."""

import argparse
import csv
import json
import socket
import shlex
import subprocess
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

from state import PROJECT, MS, Twin, load_model
from build import BASE, EXTRA, parse_args

POLICIES = ("a3", "prb", "rf", "rf-prb")
FIELDS = ["observation_id", "time_ns", "imsi", "source_cell", "candidate_cell",
          "connected", "pending", "current_delta_db", "predicted_delta_200_db",
          "serving_prb", "candidate_prb", "serving_age_ms", "candidate_age_ms",
          "reason", "forecast_bonus_db", "selected"]
FEATURE_FIELDS = ["time_ns", "imsi", "bwp", "serving_cell", "candidate_cell", *BASE, *EXTRA]


class PublishedCsv:
    """Read exactly the byte prefix committed by the simulator at this barrier."""

    def __init__(self, stream):
        self.stream = stream
        self.fields = None

    def until(self, end):
        size = end - self.stream.tell()
        if size < 0:
            raise ValueError("Observation watermark moved backwards")
        if size == 0:
            return []
        payload = self.stream.read(size)
        if len(payload) != size or not payload.endswith(b"\n"):
            raise ValueError("Published trace watermark is not a complete CSV prefix")
        lines = payload.decode().splitlines()
        if self.fields is None:
            self.fields = next(csv.reader([lines.pop(0)]))
        return list(csv.DictReader(lines, fieldnames=self.fields))


class Barrier:
    def __init__(self, output, policy, model, stack):
        self.output = output
        self.policy = policy
        self.model = model
        self.stack = stack
        self.twin = None
        self.evidence = self.writer("twin-evidence.csv", FIELDS)
        self.features = self.writer("twin-features.csv", FEATURE_FIELDS)
        self.timing = self.writer("twin-python-timing.csv", [
            "observation_id", "time_ns", "observed_wall_ns", "reply_wall_ns",
            "observation_transfer_ns", "feature_ns", "model_ns", "decision_ns", "batch"])

    def writer(self, name, fields):
        writer = csv.DictWriter(self.stack.enter_context((self.output / name).open("x", newline="")),
                                fields, extrasaction="ignore")
        writer.writeheader()
        return writer

    def observe(self, conn, line, observed):
        version, obs, stamp, sent, grid_end, slot_end, *values = map(int, line.split())
        if version != 1 or obs * 20 * MS != stamp or len(values) % 4:
            raise ValueError("Invalid observation envelope")
        status = {imsi: (serving, bool(connected), bool(pending))
                  for imsi, serving, connected, pending in
                  zip(values[::4], values[1::4], values[2::4], values[3::4])}
        if len(status) * 4 != len(values):
            raise ValueError("Duplicate IMSI in observation")
        if self.twin is None:
            settings = parse_args(self.output)
            self.twin = Twin(self.policy, self.model, MS // 2**int(settings["numerology"]),
                             float(settings["hysteresis"]), int(settings["tttMs"]) * MS)
            self.start_ns = round(float(settings["evaluationStart"]) * 1e9)
            self.grid = PublishedCsv(self.stack.enter_context((self.output / "grid.csv").open("rb")))
            self.slots = PublishedCsv(self.stack.enter_context((self.output / "prb-slots.csv").open("rb")))
        start = time.monotonic_ns()
        frames = [row for row in self.grid.until(grid_end) if int(row["time_ns"]) == stamp]
        candidates = self.twin.update(stamp, frames, self.slots.until(slot_end), status)
        feature_done = time.monotonic_ns()
        batch, model_ns = self.twin.predict(candidates)
        began_decision = time.monotonic_ns()
        decisions, reasons = self.twin.decide(stamp, self.start_ns)
        decision_ns = time.monotonic_ns() - began_decision
        reply = " ".join(map(str, [1, obs, stamp, len(decisions),
                                   *(item for command in decisions for item in command)])) + "\n"
        sent_reply = time.monotonic_ns()
        try:
            conn.sendall(reply.encode())
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            # No confirmed delivery. The simulator independently checks current source and pending state.
            for imsi, _, _ in decisions:
                self.twin.ues[imsi].policy.emitted = False
            return
        self.timing.writerow(dict(observation_id=obs, time_ns=stamp, observed_wall_ns=observed,
                                  reply_wall_ns=sent_reply, observation_transfer_ns=observed-sent,
                                  feature_ns=feature_done-start + began_decision-feature_done-model_ns,
                                  model_ns=model_ns, decision_ns=decision_ns, batch=batch))
        selected = {imsi: cell for imsi, _, cell in decisions}
        logged = set()
        for row in candidates:
            imsi, cell = row["imsi"], row["candidate_cell"]
            ue = self.twin.ues[imsi]
            self.features.writerow(row)
            logged.add((imsi, cell))
            reason = reasons[imsi]
            chosen = reason.get("candidate_cell") == cell
            self.evidence.writerow(dict(row, observation_id=obs, source_cell=ue.serving,
                                        connected=int(ue.connected), pending=int(ue.pending),
                                        current_delta_db=row["delta_rsrp"],
                                        predicted_delta_200_db=ue.predictions.get(cell),
                                        reason=reason["reason"] if chosen or "candidate_cell" not in reason
                                        else "other_candidate",
                                        forecast_bonus_db=reason.get("forecast_bonus_db") if chosen else None,
                                        selected=int(selected.get(imsi) == cell)))
        for imsi, ue in self.twin.ues.items():
            candidate = selected.get(imsi)
            if candidate is not None and (imsi,candidate) in logged:
                continue
            if candidate is not None or not any(key[0] == imsi for key in logged):
                reason = reasons[imsi]
                self.evidence.writerow(dict(observation_id=obs, time_ns=stamp, imsi=imsi,
                                            source_cell=ue.serving, candidate_cell=candidate,
                                            connected=int(ue.connected), pending=int(ue.pending),
                                            reason=reason["reason"], selected=int(candidate is not None),
                                            forecast_bonus_db=reason.get("forecast_bonus_db")))


def run(output, policy, model, scenario):
    output = output.resolve()
    if output.exists():
        raise ValueError("Live run requires a new output directory")
    artifact = load_model(model) if policy.startswith("rf") else None
    # Keep socket path short and create a fresh endpoint for each run.
    with tempfile.TemporaryDirectory(prefix="hdt-twin-") as temporary, ExitStack() as stack:
        unix = Path(temporary) / "barrier.sock"
        listener = stack.enter_context(socket.socket(socket.AF_UNIX))
        listener.bind(str(unix))
        listener.listen(1)
        listener.settimeout(0.25)
        command = ["./ns3", "run", "--no-build", "handover-digital-twin", "--",
                   *shlex.split(scenario), "--handover=0", "--measurementMs=20", "--gridMs=20",
                   f"--output={output}", f"--twinSocket={unix}"]
        child = subprocess.Popen(command, cwd=PROJECT.parents[1])
        barrier = None
        try:
            while child.poll() is None:
                try:
                    conn, _ = listener.accept()
                except TimeoutError:
                    continue
                with conn:
                    conn.settimeout(0.25)
                    with conn.makefile("rb") as stream:
                        line = stream.readline(65536)
                        observed = time.monotonic_ns()
                        if not line.endswith(b"\n"):
                            continue
                        if barrier is None:
                            barrier = Barrier(output, policy, artifact, stack)
                        barrier.observe(conn, line, observed)
        except BaseException:
            child.terminate()
            child.wait(timeout=10)
            raise
        if child.returncode or not (output / "summary.csv").exists() or barrier is None:
            raise RuntimeError(f"Live simulation failed: {child.returncode}")
    (output / "twin-run.json").write_text(json.dumps(
        dict(policy=policy, model=str(model.resolve()), scenario=scenario, phy_timestamp_ewma=True), indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--policy", choices=POLICIES, default="rf-prb")
    p.add_argument("--scenario", required=True)
    p.add_argument("--model", type=Path, default=PROJECT /
                   "results/ml-pilot.72VTb1/models/rf-basic-200ms.pkl")
    a = p.parse_args()
    run(a.output, a.policy, a.model, a.scenario)
