"""Correlate an audited PacketRusher replay with its original ns-3 command."""
import argparse
import hashlib
import json
from pathlib import Path

from long_audit import rows


def correlate(sim, lab):
    result = json.loads((lab / "result.json").read_text())
    analysis = json.loads((lab / "analysis.json").read_text())
    replay = result["twin_replay"]
    assert replay["mode"] == "recorded-ns3-command-replay"
    command_trace = sim / "twin-commands.csv"
    assert hashlib.sha256(command_trace.read_bytes()).hexdigest() == replay["sha256"]
    command, = [row for row in rows(sim, "twin-commands") if row == replay["original"]]
    events = [row for row in rows(sim, "external-handover-events")
              if row["decision_id"] == command["decision_id"]]
    applied, = [int(row["event_time_ns"]) for row in events if row["event"] == "applied"]
    assert all(row["imsi"] == command["imsi"] and row["source_cell"] == command["source_cell"]
               and row["target_cell"] == command["target_cell"] for row in events)
    assert replay["target"] == result["target"] and replay["source"] == result["source"]
    target_state, = [row for row in result["post"]["ues"] if row["ue"] == replay["ue"]]
    target_dl_confirmed = analysis["udp_replies_after_switch"] > 0 and any(
        path["src"] == "198.51.100.1" and
        path["dst"] == analysis["ngap"]["HandoverNotify"][1] and path["packets"] > 0
        for path in analysis["n3_paths"])
    return {
        "schema": 1, "mode": replay["mode"],
        "ns3": {"run": str(sim.resolve()), "command_trace_sha256": replay["sha256"],
                "observation_id": int(command["observation_id"]),
                "decision_id": int(command["decision_id"]), "imsi": int(command["imsi"]),
                "source_cell": int(command["source_cell"]), "target_cell": int(command["target_cell"]),
                "decision_sim_ns": int(command["time_ns"]), "application_sim_ns": applied,
                "events_sim_ns": [{"event": row["event"], "time_ns": int(row["event_time_ns"])}
                                  for row in events]},
        "lab": {"run": str(lab.resolve()), "ue": replay["ue"], "source_gnb": replay["source"],
                "target_gnb": replay["target"], "target_ue_state": target_state,
                "target_attached": bool(target_state["connected"] and
                                        target_state["gnb"] == replay["target"]),
                "target_user_plane_observed": target_dl_confirmed,
                "ipc_command_begin_monotonic_ns": result["command_start_ns"],
                "ipc_command_end_monotonic_ns": result["command_end_ns"],
                "ipc_command_begin_unix_ns": result["wall_start_ns"],
                "ngap_capture_unix_seconds": analysis["ngap"],
                "n2_preparation_ms": analysis["n2_preparation_ms"],
                "n2_emulated_execution_ms": analysis["n2_emulated_execution_ms"],
                "notify_to_first_target_dl_ms": analysis["notify_to_first_target_dl_ms"],
                "n3_paths": analysis["n3_paths"], "udp_sent": analysis["udp_sent"],
                "udp_replies": analysis["udp_replies"], "pcap": str((lab / "n2-n3.pcap").resolve())},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("simulation", type=Path)
    parser.add_argument("laboratory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    record = correlate(args.simulation, args.laboratory)
    with args.output.open("x") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")
