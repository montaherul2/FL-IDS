#!/usr/bin/env python3
"""Shared loaders for the FL-IDS Step 6 figures-and-tables pipeline.

Reads ONLY data files produced by the FL-IDS experiment framework
(experiment_summary.csv, per_dataset_metrics.csv, training_history.csv,
per-example confusion CSVs, failed_experiments.csv). No repo code is
imported or executed. No accuracy is used anywhere in this pipeline.

Input convention: a "run directory" is the EXTRACTED results directory of
one run, e.g. ~/workspace/flids-audit/pilot-results/3seed/extracted, with:
    tables/experiment_summary.csv
    raw/<RUN_ID>/training/per_dataset_metrics.csv
    raw/<RUN_ID>/training/training_history.csv
    raw/<RUN_ID>/confusion/<experiment>_<dataset>_seed<seed>.csv
    raw/failed_experiments.csv
The <RUN_ID> subdirectory is auto-detected (the one containing confusion/).
"""
import csv
import json
import os
from collections import defaultdict

import numpy as np
import pandas as pd

# Canonical order / display names. The code is generic over whatever
# experiments/datasets a run actually contains; these lists only fix the
# presentation order and labels.
DATASET_ORDER = ["ciciot2023", "iot_diad2024", "datasense-2025"]
DATASET_LABEL = {
    "ciciot2023": "CICIoT2023",
    "iot_diad2024": "DIAD 2024",
    "datasense-2025": "DataSense 2025",
}
EXP_ORDER = [
    "centralized",
    "fedavg_iid",
    "fedavg_non_iid",
    "fedprox_non_iid",
    "fedavg_dataset_based",
    "local_client_0",
    "local_client_1",
    "local_client_2",
]
EXP_LABEL = {
    "centralized": "Centralized",
    "fedavg_iid": "FedAvg IID",
    "fedavg_non_iid": "FedAvg non-IID",
    "fedprox_non_iid": "FedProx non-IID",
    "fedavg_dataset_based": "FedAvg dataset-based",
    "local_client_0": "Local client 0",
    "local_client_1": "Local client 1",
    "local_client_2": "Local client 2",
}
# Okabe-Ito-inspired palette (colourblind-friendly).
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7",
           "#56B4E9", "#D55E00", "#F0E442", "#000000"]
RUN_COLORS = {"pilot": "#0072B2", "trio": "#E69F00"}

TOL = 1e-4  # tolerance for recomputed-vs-framework agreement


def exp_label(exp):
    """Short display label for an experiment name."""
    if exp in EXP_LABEL:
        return EXP_LABEL[exp]
    if exp.startswith("cross_"):
        # cross_<src>_to_<dst> -> "Cross <Src>→<Dst>"
        body = exp[len("cross_"):]
        src, _, dst = body.partition("_to_")
        return "Cross %s→%s" % (DATASET_LABEL.get(src, src),
                                DATASET_LABEL.get(dst, dst))
    return exp


def exp_sort_key(exp):
    if exp in EXP_ORDER:
        return (0, EXP_ORDER.index(exp))
    return (1, exp)


def ds_sort_key(ds):
    return DATASET_ORDER.index(ds) if ds in DATASET_ORDER else 99


def metrics_from_counts(tp, fp, tn, fn):
    """Binary metrics from a 2x2 table. Attack = positive class (1)."""
    n = tp + fp + tn + fn
    f1_attack = (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0
    f1_benign = (2 * tn / (2 * tn + fn + fp)) if (2 * tn + fn + fp) else 0.0
    return {
        "n": n, "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "macro_f1": (f1_attack + f1_benign) / 2.0,
        "f1_attack": f1_attack,
        "f1_benign": f1_benign,
        "fpr": (fp / (fp + tn)) if (fp + tn) else 0.0,
        "attack_recall": (tp / (tp + fn)) if (tp + fn) else 0.0,
        "pred_pos_share": ((tp + fp) / n) if n else 0.0,
    }


def count_confusion_file(path):
    """Count TP/FP/TN/FN from a per-example confusion CSV (y_true, y_pred)."""
    df = pd.read_csv(path, usecols=["y_true", "y_pred"])
    assert list(df.columns) == ["y_true", "y_pred"], path
    vc = df.value_counts(["y_true", "y_pred"]).to_dict()
    tp = int(vc.get((1, 1), 0))
    fp = int(vc.get((0, 1), 0))
    tn = int(vc.get((0, 0), 0))
    fn = int(vc.get((1, 0), 0))
    return tp, fp, tn, fn


class RunData:
    def __init__(self, label, root):
        self.label = label
        self.root = root
        raw_dir = os.path.join(root, "raw")
        # Auto-detect the run-id subdirectory (the one with confusion/).
        run_ids = [d for d in sorted(os.listdir(raw_dir))
                   if os.path.isdir(os.path.join(raw_dir, d, "confusion"))]
        if len(run_ids) != 1:
            raise ValueError("expected exactly 1 run-id dir under %s, found %s"
                             % (raw_dir, run_ids))
        self.run_id = run_ids[0]
        run_root = os.path.join(raw_dir, self.run_id)
        self.confusion_dir = os.path.join(run_root, "confusion")
        self.training_dir = os.path.join(run_root, "training")
        summary_path = os.path.join(root, "tables", "experiment_summary.csv")
        if not os.path.exists(summary_path):
            summary_path = os.path.join(self.training_dir, "experiment_summary.csv")
        self.summary = pd.read_csv(summary_path)
        self.per_seed = pd.read_csv(
            os.path.join(self.training_dir, "per_dataset_metrics.csv"))
        self.history = pd.read_csv(
            os.path.join(self.training_dir, "training_history.csv"))
        self.seeds = sorted(int(s) for s in self.per_seed["seed"].unique())
        self.datasets = sorted(self.per_seed["dataset"].unique(),
                               key=ds_sort_key)
        self.experiments = sorted(self.per_seed["experiment_name"].unique(),
                                  key=exp_sort_key)
        # failed_experiments.csv (header only == empty == good)
        failed_path = os.path.join(raw_dir, "failed_experiments.csv")
        self.failed = pd.read_csv(failed_path) if os.path.exists(failed_path) else None
        self.confusion = self._load_confusion()

    def _load_confusion(self):
        """Recount every confusion file; key (experiment, dataset, seed).

        Filename patterns (both occur in the framework output):
          <experiment>_<dataset>_seed<seed>.csv   (most experiments)
          <experiment>_seed<seed>.csv             (cross_* — the target
              dataset is already inside the experiment name)
        Resolution is driven by per_dataset_metrics.csv, so no pattern is
        guessed from the filename alone."""
        out = {}
        expected = {(r["experiment_name"], r["dataset"], int(r["seed"]))
                    for _, r in self.per_seed.iterrows()}
        files = {f for f in os.listdir(self.confusion_dir)
                 if f.endswith(".csv")}
        used = set()
        for exp, ds, seed in sorted(expected):
            cands = ["%s_%s_seed%d.csv" % (exp, ds, seed),
                     "%s_seed%d.csv" % (exp, seed)]
            found = [c for c in cands if c in files]
            if len(found) != 1:
                raise ValueError(
                    "confusion file for (%s, %s, %s): candidates %s, found %s"
                    % (exp, ds, seed, cands, found))
            fname = found[0]
            used.add(fname)
            tp, fp, tn, fn = count_confusion_file(
                os.path.join(self.confusion_dir, fname))
            out[(exp, ds, seed)] = metrics_from_counts(tp, fp, tn, fn)
        extra = files - used
        if extra:
            raise ValueError("unexpected confusion files: %s" % sorted(extra))
        return out

    def aggregate(self):
        """Per (experiment, dataset): mean +- std (sample, ddof=1) across
        seeds of every recomputed metric. Returns a DataFrame."""
        rows = []
        for exp in self.experiments:
            for ds in self.datasets:
                vals = [self.confusion[(exp, ds, s)] for s in self.seeds
                        if (exp, ds, s) in self.confusion]
                if not vals:
                    continue
                row = {"experiment": exp, "dataset": ds, "seeds": len(vals)}
                for col in ("macro_f1", "f1_attack", "f1_benign",
                            "fpr", "attack_recall", "pred_pos_share"):
                    arr = np.array([v[col] for v in vals], dtype=float)
                    row[col + "_mean"] = float(arr.mean())
                    row[col + "_std"] = float(arr.std(ddof=1)) if len(arr) > 1 else 0.0
                row["n_test_mean"] = float(np.mean([v["n"] for v in vals]))
                row["n_test_min"] = int(min(v["n"] for v in vals))
                row["n_test_max"] = int(max(v["n"] for v in vals))
                rows.append(row)
        return pd.DataFrame(rows)

    def per_seed_table(self):
        """Recomputed per-seed metrics, one row per (experiment, dataset, seed)."""
        rows = []
        for (exp, ds, seed), v in sorted(self.confusion.items(),
                                         key=lambda kv: (exp_sort_key(kv[0][0]),
                                                        ds_sort_key(kv[0][1]),
                                                        kv[0][2])):
            rows.append({"experiment": exp, "dataset": ds, "seed": seed,
                         "n": v["n"], "tp": v["tp"], "fp": v["fp"],
                         "tn": v["tn"], "fn": v["fn"],
                         "macro_f1": v["macro_f1"], "f1_attack": v["f1_attack"],
                         "f1_benign": v["f1_benign"], "fpr": v["fpr"],
                         "attack_recall": v["attack_recall"],
                         "pred_pos_share": v["pred_pos_share"]})
        return pd.DataFrame(rows)

    def val_series(self):
        """Pooled-validation macro-F1 per round: mean +- std across seeds,
        per federated experiment. NOTE: the framework's per-round validation
        metric is POOLED across datasets, so it hides per-dataset collapse;
        this is stated in every figure/table built from it."""
        h = self.history
        r = h[h["round"].notna() & h["macro_f1"].notna()].copy()
        r["round"] = r["round"].astype(int)
        rows = []
        for (exp, rnd), g in r.groupby(["experiment_name", "round"]):
            rows.append({
                "experiment": exp, "round": int(rnd),
                "macro_f1_mean": float(g["macro_f1"].mean()),
                "macro_f1_std": float(g["macro_f1"].std(ddof=1)) if len(g) > 1 else 0.0,
                "attack_recall_mean": float(g["attack_recall"].mean()),
                "fpr_mean": float(g["fpr"].mean()),
                "seeds": len(g),
            })
        return pd.DataFrame(rows).sort_values(["experiment", "round"])

    def verify(self):
        """Recomputed-from-confusion vs framework-reported agreement.
        Returns (checks, mismatches): checks is a list of dicts with the
        max absolute difference per comparison; mismatches lists any
        comparison whose max diff exceeds TOL."""
        checks, mismatches = [], []
        # 1. Per-seed macro-F1: recount vs per_dataset_metrics.
        diffs = []
        for _, r in self.per_seed.iterrows():
            rec = self.confusion[(r["experiment_name"], r["dataset"], int(r["seed"]))]
            diffs.append(abs(rec["macro_f1"] - float(r["macro_f1"])))
        checks.append({"comparison": "per-seed macro_f1: confusion recount vs "
                                    "per_dataset_metrics.csv",
                       "n": len(diffs), "max_abs_diff": float(max(diffs))})
        # 2. Per-seed FPR and attack F1.
        for col in ("fpr", "f1_attack"):
            diffs = []
            for _, r in self.per_seed.iterrows():
                rec = self.confusion[(r["experiment_name"], r["dataset"], int(r["seed"]))]
                if col == "f1_attack":
                    diffs.append(abs(rec["f1_attack"] - float(r["attack_f1"])))
                else:
                    diffs.append(abs(rec["fpr"] - float(r["fpr"])))
            checks.append({"comparison": "per-seed %s: confusion recount vs "
                                        "per_dataset_metrics.csv" % col,
                           "n": len(diffs), "max_abs_diff": float(max(diffs))})
        # 3. Aggregated mean/std: recomputed vs experiment_summary.csv.
        agg = self.aggregate().set_index(["experiment", "dataset"])
        for col, scol in (("macro_f1", "macro_f1_mean"),
                          ("fpr", "fpr_mean"),
                          ("attack_recall", "attack_recall_mean")):
            diffs = []
            for _, r in self.summary.iterrows():
                key = (r["experiment_name"], r["dataset"])
                diffs.append(abs(agg.loc[key, col + "_mean"] - float(r[scol])))
            checks.append({"comparison": "aggregated %s mean: recomputed vs "
                                        "experiment_summary.csv" % col,
                           "n": len(diffs), "max_abs_diff": float(max(diffs))})
        diffs = []
        for _, r in self.summary.iterrows():
            key = (r["experiment_name"], r["dataset"])
            diffs.append(abs(agg.loc[key, "macro_f1_std"] - float(r["macro_f1_std"])))
        checks.append({"comparison": "aggregated macro_f1 std (sample, ddof=1): "
                                    "recomputed vs experiment_summary.csv",
                       "n": len(diffs), "max_abs_diff": float(max(diffs))})
        # 4. Failed experiments must be empty.
        n_failed = 0 if self.failed is None else len(self.failed)
        checks.append({"comparison": "failed_experiments.csv row count (must be 0)",
                       "n": 1, "max_abs_diff": float(n_failed)})
        for c in checks:
            c["pass"] = c["max_abs_diff"] <= TOL
            if not c["pass"]:
                mismatches.append(c)
        return checks, mismatches


def load_run(label, root):
    return RunData(label, root)
