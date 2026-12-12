"""Draw measured replay stages on separate ns-3 and laboratory time axes."""
import argparse
from decimal import Decimal
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("figure", type=Path)
    args = parser.parse_args()
    record = json.loads(args.record.read_text())
    ns3, lab = record["ns3"], record["lab"]
    reference = ns3["decision_sim_ns"]
    stages = [("Decision", 0)] + [
        (row["event"].capitalize(), (row["time_ns"]-reference)/1e6)
        for row in ns3["events_sim_ns"]]
    markers = lab["ngap_capture_unix_seconds"]
    begin = Decimal(markers["HandoverRequired"][0])
    network = [(name.removeprefix("Handover"), float((Decimal(data[0])-begin)*1000))
               for name, data in markers.items()]
    network.append(("First target DL", network[-1][1]+lab["notify_to_first_target_dl_ms"]))
    fig, axes = plt.subplots(2, 1, figsize=(9, 5), layout="constrained")
    for ax, data, xlabel in zip(
            axes, (stages, network),
            ("Simulation time from decision (ms)", "PCAP time from HandoverRequired (ms)")):
        ax.scatter([time for _, time in data], range(len(data)), color="#176E78")
        ax.set(yticks=range(len(data)), yticklabels=[name for name, _ in data], xlabel=xlabel)
        ax.grid(axis="x", alpha=0.25)
        ax.invert_yaxis()
    fig.suptitle(f"Recorded command {ns3['decision_id']} and isolated N2 replay")
    with args.figure.open("xb") as output:
        fig.savefig(output, format="pdf")


if __name__ == "__main__":
    main()
