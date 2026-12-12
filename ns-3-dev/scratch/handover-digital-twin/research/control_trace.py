"""Export the measured causal path of one applied live command."""
import argparse
import json
from pathlib import Path

from long_audit import rows


def trace(run, decision):
    command, = [row for row in rows(run, "twin-commands") if row["decision_id"] == decision]
    obs = command["observation_id"]
    timing, = [row for row in rows(run, "twin-python-timing") if row["observation_id"] == obs]
    ipc, = [row for row in rows(run, "twin-ipc") if row["observation_id"] == obs]
    evidence, = [row for row in rows(run, "twin-evidence")
                 if row["observation_id"] == obs and row["imsi"] == command["imsi"]
                 and row["candidate_cell"] == command["target_cell"] and row["selected"] == "1"]
    events = [row for row in rows(run, "external-handover-events") if row["decision_id"] == decision]
    assert ipc["status"] == "ok"
    assert timing["time_ns"] == ipc["time_ns"] == command["time_ns"] == evidence["time_ns"]
    assert evidence["source_cell"] == command["source_cell"]
    assert int(timing["observation_transfer_ns"]) == int(timing["observed_wall_ns"]) - int(ipc["send_wall_ns"])
    return {
        "run": str(run.resolve()), "command": command, "decision_evidence": evidence,
        "simulator_events": events, "ipc_status": ipc["status"],
        "wall_monotonic_ns": {**{field: int(ipc[field]) for field in ("send_wall_ns", "response_wall_ns")},
                              **{field: int(timing[field]) for field in ("observed_wall_ns", "reply_wall_ns")}},
        "measured_wall_stage_ns": {
            **{field: int(timing[field]) for field in ("observation_transfer_ns", "feature_ns",
                                                       "model_ns", "decision_ns")},
            "response_transfer_ns": int(ipc["response_wall_ns"]) - int(timing["reply_wall_ns"])},
        "rf_batch_size": int(timing["batch"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("decision_id")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = trace(args.run, args.decision_id)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
