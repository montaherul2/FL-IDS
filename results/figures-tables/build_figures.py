#!/usr/bin/env python3
"""Step 6 figures: matplotlib plots built ONLY from the real run data
(per-example confusion recounts + training_history.csv via flids_common).

Figures:
  (a) fig_val_curves_<run>.png — pooled-validation macro-F1 per round,
      mean +- 1 std across seeds, one line per federated experiment.
      The framework's per-round validation metric is POOLED across
      datasets, so it hides per-dataset collapse; the caption says so.
  (b) fig_test_bars_<run>.png — test macro-F1 mean +- 1 std per
      experiment per dataset; fig_test_bars_pilot_vs_trio.png groups
      pilot vs trio bars when both runs are given.
  (c) fig_collapse_<run>.png — collapse evidence: share of test examples
      predicted as attack, and FPR, per (experiment, dataset) cell.

All PNGs at 300 dpi. Accuracy is never plotted.

Usage:
    python build_figures.py --pilot <pilot extracted dir> [--trio <trio extracted dir>] [--out <dir>]
"""
import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flids_common import (DATASET_LABEL, PALETTE, RUN_COLORS, ds_sort_key,
                          exp_label, exp_sort_key, load_run)

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.labelsize": 11,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "figure.dpi": 150,
})


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)
    print("wrote %s" % path)


def val_curves(run, out_dir):
    """(a) Pooled-validation macro-F1 curves, mean +- 1 std across seeds."""
    vs = run.val_series()
    exps = sorted(vs["experiment"].unique(), key=exp_sort_key)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    for i, exp in enumerate(exps):
        g = vs[vs["experiment"] == exp].sort_values("round")
        color = PALETTE[i % len(PALETTE)]
        ax.plot(g["round"], g["macro_f1_mean"], label=exp_label(exp),
                color=color, lw=1.8)
        ax.fill_between(g["round"],
                        g["macro_f1_mean"] - g["macro_f1_std"],
                        g["macro_f1_mean"] + g["macro_f1_std"],
                        color=color, alpha=0.18, lw=0)
    ax.set_xlabel("Round")
    ax.set_ylabel("Pooled validation macro-F1")
    ax.set_title("Validation macro-F1 by round — %s (3 seeds, mean ± 1 std)\n"
                 "pooled validation: hides per-dataset collapse, see test tables"
                 % run.label, fontsize=11)
    ax.set_xlim(1, 20)
    ax.set_ylim(0, 1.0)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right", framealpha=0.9)
    _save(fig, os.path.join(out_dir, "fig_val_curves_%s.png" % run.label))


def short_label(exp):
    """Abbreviated label for crowded bar-chart axes. Full names are in the
    tables; abbreviations: FA = FedAvg, FP = FedProx, DB = dataset-based,
    LC = local client, C = CICIoT2023, D = DIAD 2024, S = DataSense 2025."""
    short = {
        "centralized": "Central.",
        "fedavg_iid": "FA-IID",
        "fedavg_non_iid": "FA-nIID",
        "fedprox_non_iid": "FP-nIID",
        "fedavg_dataset_based": "FA-DB",
        "local_client_0": "LC 0",
        "local_client_1": "LC 1",
        "local_client_2": "LC 2",
    }
    if exp in short:
        return short[exp]
    if exp.startswith("cross_"):
        body = exp[len("cross_"):]
        src, _, dst = body.partition("_to_")
        code = {"ciciot2023": "C", "iot_diad2024": "D", "datasense-2025": "S"}
        return "%s→%s" % (code.get(src, src), code.get(dst, dst))
    return exp


def test_bars(runs, out_dir, combined_name=None):
    """(b) Test macro-F1 mean +- 1 std, grouped bars per experiment,
    one panel per dataset. `runs` is a list of (label, RunData)."""
    datasets = sorted({ds for _, r in runs for ds in r.datasets}, key=ds_sort_key)
    experiments = sorted({e for _, r in runs for e in r.experiments},
                         key=exp_sort_key)
    aggs = {label: r.aggregate().set_index(["experiment", "dataset"])
            for label, r in runs}
    n_panels = len(datasets)
    fig, axes = plt.subplots(1, n_panels, figsize=(6.0 * n_panels, 5.0),
                             sharey=True)
    if n_panels == 1:
        axes = [axes]
    x = np.arange(len(experiments))
    width = 0.8 / max(len(runs), 1)
    for ax, ds in zip(axes, datasets):
        for j, (label, run) in enumerate(runs):
            agg = aggs[label]
            means, stds = [], []
            for exp in experiments:
                if (exp, ds) in agg.index:
                    means.append(agg.loc[(exp, ds), "macro_f1_mean"])
                    stds.append(agg.loc[(exp, ds), "macro_f1_std"])
                else:
                    means.append(np.nan)
                    stds.append(np.nan)
            off = (j - (len(runs) - 1) / 2.0) * width
            bars = ax.bar(x + off, means, width, yerr=stds, capsize=3,
                          label=label, color=RUN_COLORS.get(label, PALETTE[j]),
                          error_kw={"elinewidth": 1.2})
            # collapse flag: FPR ~ 1.0 means the cell predicts attack for
            # (almost) every test example.
            for xi, exp in enumerate(experiments):
                if (exp, ds) in agg.index and agg.loc[(exp, ds), "fpr_mean"] > 0.95:
                    ax.text(x[xi] + off, 0.03, "✕", ha="center", va="bottom",
                            fontsize=12, color="#D55E00", fontweight="bold")
        ax.set_title(DATASET_LABEL.get(ds, ds))
        ax.set_xticks(x)
        ax.set_xticklabels([short_label(e) for e in experiments], rotation=40,
                           ha="right", fontsize=9)
        ax.set_ylim(0, 1.0)
        ax.grid(True, axis="y", alpha=0.3)
        ax.axhline(0.5, color="grey", lw=0.8, ls="--", alpha=0.6)
    axes[0].set_ylabel("Test macro-F1 (mean ± 1 std, 3 seeds)")
    axes[0].legend(title="Run", loc="lower left")
    fig.suptitle("Test macro-F1 by experiment and dataset"
                 + (" — pilot vs trio" if len(runs) > 1 else " — %s" % runs[0][0])
                 + "\n✕ = FPR > 0.95 (cell predicts attack for nearly every test example)"
                 + "\nFA = FedAvg, FP = FedProx, DB = dataset-based, LC = local client, "
                   "C = CICIoT2023, D = DIAD 2024, S = DataSense 2025",
                 fontsize=10)
    name = combined_name or ("fig_test_bars_%s.png" % runs[0][0])
    _save(fig, os.path.join(out_dir, name))


def collapse_figure(run, out_dir):
    """(c) Collapse evidence: predicted-attack share and FPR per cell."""
    agg = run.aggregate()
    agg = agg.sort_values(["dataset", "experiment"],
                          key=lambda s: s.map(
                              lambda v: ds_sort_key(v) if v in
                              ("ciciot2023", "iot_diad2024", "datasense-2025")
                              else exp_sort_key(v)))
    labels = ["%s\n%s" % (exp_label(r["experiment"]),
                          DATASET_LABEL.get(r["dataset"], r["dataset"]))
              for _, r in agg.iterrows()]
    n = len(labels)
    fig, axes = plt.subplots(1, 2, figsize=(11, max(4.5, 0.42 * n)),
                             sharey=True)
    colors = [PALETTE[ds_sort_key(ds) % len(PALETTE)]
              for ds in agg["dataset"]]
    axes[0].barh(np.arange(n), agg["pred_pos_share_mean"],
                 xerr=agg["pred_pos_share_std"], color=colors, capsize=2)
    axes[0].set_xlim(0, 1.02)
    axes[0].set_xlabel("Share of test examples predicted as attack")
    axes[0].set_title("Predicted-attack share")
    axes[0].axvline(1.0, color="#D55E00", lw=1.2, ls="--")
    axes[1].barh(np.arange(n), agg["fpr_mean"], xerr=agg["fpr_std"],
                 color=colors, capsize=2)
    axes[1].set_xlim(0, 1.02)
    axes[1].set_xlabel("False positive rate (FPR)")
    axes[1].set_title("FPR (benign predicted as attack)")
    axes[1].axvline(1.0, color="#D55E00", lw=1.2, ls="--")
    axes[0].set_yticks(np.arange(n))
    axes[0].set_yticklabels(labels, fontsize=9)
    axes[0].invert_yaxis()
    for ax in axes:
        ax.grid(True, axis="x", alpha=0.3)
    fig.suptitle("Collapse evidence — %s (3 seeds, mean ± 1 std)\n"
                 "a cell at 1.0 predicts attack for EVERY test example "
                 "(recall 1.0, FPR 1.0, F1 benign 0)" % run.label, fontsize=11)
    _save(fig, os.path.join(out_dir, "fig_collapse_%s.png" % run.label))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", required=True, help="pilot extracted results dir")
    ap.add_argument("--trio", default=None, help="trio extracted results dir")
    ap.add_argument("--out", required=True, help="output directory")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    pilot = load_run("pilot", args.pilot)
    val_curves(pilot, args.out)
    collapse_figure(pilot, args.out)
    runs = [("pilot", pilot)]
    trio = None
    if args.trio:
        trio = load_run("trio", args.trio)
        val_curves(trio, args.out)
        collapse_figure(trio, args.out)
        runs.append(("trio", trio))
        test_bars(runs, args.out,
                  combined_name="fig_test_bars_pilot_vs_trio.png")
    else:
        test_bars(runs, args.out)
    print("figures written to %s" % args.out)


if __name__ == "__main__":
    main()
