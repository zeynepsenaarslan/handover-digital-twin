"""Replay the existing controlled ns-3 twin command into the separate core lab."""
import csv
import hashlib

def read_command(path, live_state):
    with path.open(newline="") as stream:
        command, = list(csv.DictReader(stream))
    # Explicit mapping for the previously measured two-cell controlled scenario.
    ue_map = {"2": 1}
    gnb_map = {"1": "000008", "2": "000009"}
    ue = ue_map[command["imsi"]]
    source = gnb_map[command["source_cell"]]
    target = gnb_map[command["target_cell"]]
    current, = [row for row in live_state["ues"] if row["ue"] == ue]
    if (not current["ready"] or current["gnb"] != source or target == source or
            target not in {g["id"] for g in live_state["gnbs"] if g["ready"]}):
        raise ValueError("Replay source or target differs from the ready live topology")
    return {"path": str(path.resolve()), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "original": command, "ue": ue, "source": source, "target": target,
            "mode": "recorded-ns3-command-replay"}
