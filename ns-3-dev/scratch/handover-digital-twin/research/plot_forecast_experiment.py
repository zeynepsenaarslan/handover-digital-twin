"""Plot archived, independently split 200 ms model results without retraining."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree_report", type=Path)
    parser.add_argument("recurrent_report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    tree = json.loads(args.tree_report.read_text())["results"]["200"]["models"]
    gru = json.loads(args.recurrent_report.read_text())["200"]["gru"]
    models = [tree["persistence"], tree["linear"], tree["rf_existing"], tree["xgboost"], gru]
    names = ["Persistence", "Doğrusal", "RF", "XGBoost", "GRU"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), layout="constrained")
    colors = ["#17365d", "#d9792b", "#17365d", "#17365d", "#17365d"]
    for ax, field, label in zip(axes, ("mae_db", "top1_accuracy", "recall"),
                                ("MAE (dB)", "Aday top-1 (%)", "+3 dB duyarlılık (%)")):
        values = [m[field] * (100 if field != "mae_db" else 1) for m in models]
        bars = ax.bar(names, values, color=colors)
        ax.bar_label(bars, fmt="%.1f", padding=2, fontsize=8)
        ax.set_ylabel(label)
        ax.tick_params(axis="x", labelrotation=30)
        ax.set_ylim(0, max(values)*1.17)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("200 ms tahmin — bağımsız kısa test koşuları")
    args.output.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output / "tahmin-modelleri-200ms.svg")
    fig.savefig(args.output / "tahmin-modelleri-200ms.png", dpi=300)


if __name__ == "__main__":
    main()
