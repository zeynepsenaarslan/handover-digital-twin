"""Plot exact-horizon test MAE from separately retained model reports."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("multi", type=Path)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    multi = json.loads(args.multi.read_text())["horizons"]
    base = json.loads(args.base.read_text())["models"]
    horizons = (100, 200, 300, 500)
    fig, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for name, label, color in (("persistence", "Persistence", "#17365d"),
                               ("rf_existing", "RF", "#7392b1"),
                               ("xgboost", "XGBoost", "#d9792b"),
                               ("gru", "GRU", "#a14e1c")):
        values = []
        for horizon in horizons:
            models = base if horizon == 200 else multi[str(horizon)]["models"]
            entry = models.get(name)
            values.append((entry["test"]["mae_db"] if horizon == 200 else entry["mae_db"])
                          if entry else np.nan)
        axis.plot(horizons, values, marker="o", label=label, color=color)
    axis.set(xlabel="Tahmin ufku (ms)", ylabel="Test MAE (dB)", xticks=horizons,
             title="Farklı ufuklarda sabit hücre çifti tahmini")
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend()
    fig.text(.5, -.02, "Her ufuk farklı sayıda geçerli hedef içerir. 300 ms RF modeli yoktur.",
             ha="center", fontsize=9)
    args.output.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output / "tahmin-ufuklari.svg", bbox_inches="tight")
    fig.savefig(args.output / "tahmin-ufuklari.png", bbox_inches="tight", dpi=300)


if __name__ == "__main__":
    main()
