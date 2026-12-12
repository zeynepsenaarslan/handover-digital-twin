"""Replay one completed ns-3 command in the isolated two-gNB PacketRusher lab."""
import argparse
import csv
import hashlib
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace


def replay(lab, simulation, output, decision_id):
    source_file = simulation / "twin-commands.csv"
    with source_file.open(newline="") as stream:
        command, = [row for row in csv.DictReader(stream) if row["decision_id"] == decision_id]
    with (simulation / "external-handover-events.csv").open(newline="") as stream:
        if not any(row["decision_id"] == decision_id and row["event"] == "completed"
                   for row in csv.DictReader(stream)):
            raise ValueError("The selected NS-3 command has no completed handover")

    def read_command(path, state):
        # Map roles, not network identifiers, into the isolated two-gNB fixture.
        ue, = state["ues"]
        if not ue["ready"] or not ue["connected"] or not ue["active_pdu_sessions"]:
            raise ValueError("Laboratory UE has no active PDU session")
        source = ue["gnb"]
        target, = [gnb["id"] for gnb in state["gnbs"] if gnb["ready"] and gnb["id"] != source]
        if command["source_cell"] == command["target_cell"]:
            raise ValueError("Source and target roles must differ")
        return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    original=command, ue=ue["ue"], source=source, target=target,
                    mode="recorded-ns3-command-replay", mapping="one-to-one-roles-per-replay")

    implementation = lab / "lab-final.py"
    spec = importlib.util.spec_from_file_location("local_core_lab", implementation)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.modules["twin_bridge"] = SimpleNamespace(read_command=read_command)
    sys.argv = [str(implementation), str(output), str(source_file)]
    module.experiment(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("simulation", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("decision_id")
    args = parser.parse_args()
    replay(args.lab.resolve(), args.simulation.resolve(), args.output.absolute(), args.decision_id)
