"""Plot common-split model metrics, retaining the test-set context."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    results = json.loads(args.report.read_text())["models"]
    keys = ("persistence", "linear", "rf_existing", "xgboost", "gru")
    names = ("Persistence", "Doğrusal", "RF", "XGBoost", "GRU")
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
    for axis, field, title in zip(axes.flat,
                                  ("mae_db", "f1", "pr_auc_average_precision", "top1_accuracy"),
                                  ("MAE (dB)", "+3 dB eşiği F1", "+3 dB eşiği PR-AUC",
                                   "Aday top-1 doğruluğu")):
        values = [results[key]["test"][field] for key in keys]
        bars = axis.bar(names, values, color=["#17365d", "#8ba2b8", "#17365d", "#d9792b", "#ad5b24"])
        axis.bar_label(bars, fmt="%.2f", padding=2, fontsize=8)
        axis.set_ylabel(title)
        axis.set_ylim(0, max(values)*1.17)
        axis.tick_params(axis="x", labelrotation=25)
        axis.spines[["top", "right"]].set_visible(False)
    fig.suptitle("200 ms sabit hücre çifti tahmini · bağımsız test")
    args.output.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output / "tahmin-tam-metrikler.svg")
    fig.savefig(args.output / "tahmin-tam-metrikler.png", dpi=300)


if __name__ == "__main__":
    main()
