"""One-command, reproducible paper benchmark across all datasets.

Runs each dataset as its own federated benchmark (the three datasets share no
feature columns), aggregates the per-seed metrics, and writes the paper assets:

  paper/results/all_metrics.csv
  paper/results/summary_mean_std.csv
  paper/tables/main_results.md
  paper/tables/main_results.tex
  paper/figures/*.png
  paper/PAPER_DRAFT.md
  paper/run_manifest.json

Examples
--------
Quick end-to-end check on real data (all three datasets, 1 seed, few rounds):

    python scripts/run_paper.py --quick

Full paper run (3 seeds, 20 rounds, 40 centralized epochs):

    python scripts/run_paper.py

Re-aggregate existing runs without training:

    python scripts/run_paper.py --no-run --run-id-prefix paper
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from flids.config import load_config  # noqa: E402
from flids.experiments import run_stage  # noqa: E402
from flids.reproducibility import write_json  # noqa: E402

DEFAULT_DATASETS = ["ciciot2023", "iot_diad2024", "datasense-2025"]
DATASET_LABELS = {
    "ciciot2023": "CICIoT2023",
    "iot_diad2024": "DIAD-2024",
    "datasense-2025": "DataSense-2025",
}
METHOD_ORDER = [
    "centralized",
    "local",
    "fedavg_iid",
    "fedavg_non_iid",
    "fedprox_non_iid",
]
METHOD_LABELS = {
    "centralized": "Centralized",
    "local": "Local-only",
    "fedavg_iid": "FedAvg (IID)",
    "fedavg_non_iid": "FedAvg (Dirichlet)",
    "fedprox_non_iid": "FedProx (Dirichlet)",
}
METRICS = [
    "macro_f1", "attack_recall", "fpr", "accuracy",
    "precision", "recall", "weighted_f1", "mcc", "roc_auc", "pr_auc",
    "communication_bytes", "training_time_seconds",
]
MAIN_METRICS = ["macro_f1", "attack_recall", "fpr", "accuracy"]
METHOD_COLORS = {
    "centralized": "#222222",
    "local": "#999999",
    "fedavg_iid": "#1f77b4",
    "fedavg_non_iid": "#ff7f0e",
    "fedprox_non_iid": "#2ca02c",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run and aggregate the per-dataset FL-IDS paper benchmark."
    )
    parser.add_argument("--config", default="configs/paper.yaml")
    parser.add_argument(
        "--datasets", nargs="+", default=["all"],
        help="'all' or one/more dataset keys (e.g. ciciot2023 datasense-2025).",
    )
    parser.add_argument("--seeds", nargs="+", type=int, default=None)
    parser.add_argument("--rounds", type=int, default=None)
    parser.add_argument("--clients", type=int, default=None)
    parser.add_argument("--local-epochs", type=int, default=None)
    parser.add_argument("--centralized-epochs", type=int, default=None)
    parser.add_argument("--output-dir", default="results")
    parser.add_argument("--paper-dir", default="paper")
    parser.add_argument(
        "--run-id-prefix", default="paper",
        help="Per-dataset run id is '<prefix>-<dataset>'.",
    )
    parser.add_argument(
        "--quick", action="store_true",
        help="1 seed, 2 rounds, few epochs (does NOT subsample rows).",
    )
    parser.add_argument(
        "--no-run", action="store_true",
        help="Only aggregate existing runs under --output-dir.",
    )
    return parser.parse_args()


def resolve_datasets(values: list[str]) -> list[str]:
    if any(value == "all" for value in values):
        return list(DEFAULT_DATASETS)
    resolved: list[str] = []
    for value in values:
        for part in value.split(","):
            part = part.strip()
            if part and part not in resolved:
                resolved.append(part)
    unknown = [name for name in resolved if name not in DEFAULT_DATASETS]
    if unknown:
        raise SystemExit(
            f"Unknown dataset(s): {unknown}. Choose from {DEFAULT_DATASETS}."
        )
    return resolved


def build_config(args: argparse.Namespace, dataset: str) -> dict:
    seeds = args.seeds or ([42] if args.quick else [42, 123, 2026])
    rounds = args.rounds or (2 if args.quick else 20)
    local_epochs = args.local_epochs or (1 if args.quick else 2)
    centralized_epochs = args.centralized_epochs or (3 if args.quick else 40)
    clients = args.clients or 4
    overrides = {
        "datasets.enabled": [dataset],
        "project.output_dir": args.output_dir,
        "reproducibility.seeds": list(seeds),
        "clients.num_clients": clients,
        "federated.rounds": rounds,
        "federated.local_epochs": local_epochs,
        "training.local_epochs": local_epochs,
        "training.centralized_epochs": centralized_epochs,
        "experiments.cross_dataset": False,
        "experiments.multi_dataset": False,
    }
    return load_config(args.config, overrides)


def method_name(experiment_name: str) -> str:
    name = str(experiment_name)
    if name.startswith("local_client_"):
        return "local"
    return name


def run_datasets(args: argparse.Namespace, datasets: list[str]) -> tuple[dict, dict]:
    run_ids: dict[str, str] = {}
    status: dict[str, dict] = {}
    for dataset in datasets:
        run_id = f"{args.run_id_prefix}-{dataset}"
        config = build_config(args, dataset)
        run_ids[dataset] = run_id
        if args.no_run:
            status[dataset] = {"state": "not-run"}
            continue
        print(f"\n=== [{dataset}] running all stages as {run_id} ===", flush=True)
        started = time.perf_counter()
        try:
            run_stage(config, "all", run_id=run_id)
            status[dataset] = {
                "state": "ok",
                "seconds": round(time.perf_counter() - started, 2),
            }
        except Exception as error:  # keep going; report the failure honestly
            status[dataset] = {
                "state": "failed",
                "error": f"{type(error).__name__}: {error}",
                "traceback": traceback.format_exc(),
                "seconds": round(time.perf_counter() - started, 2),
            }
            print(f"!!! [{dataset}] FAILED: {status[dataset]['error']}", flush=True)
    return run_ids, status


def _read_csv(path: Path) -> pd.DataFrame | None:
    if not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        frame = pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return None
    return frame if not frame.empty else None


def collect_metrics(
    args: argparse.Namespace, run_ids: dict[str, str]
) -> tuple[pd.DataFrame | None, pd.DataFrame | None]:
    metrics_frames: list[pd.DataFrame] = []
    client_frames: list[pd.DataFrame] = []
    for dataset, run_id in run_ids.items():
        run_root = Path(args.output_dir) / "raw" / run_id / "training"
        metrics = _read_csv(run_root / "metrics.csv")
        if metrics is not None:
            metrics = metrics.copy()
            metrics["dataset"] = dataset
            metrics["run_id"] = run_id
            metrics["method"] = metrics["experiment_name"].map(method_name)
            metrics_frames.append(metrics)
        clients = _read_csv(run_root / "per_client_metrics.csv")
        if clients is not None:
            clients = clients.copy()
            clients["run_id"] = run_id
            clients["method"] = clients["experiment_name"].map(method_name)
            clients["dataset"] = dataset
            client_frames.append(clients)
    metrics_all = (
        pd.concat(metrics_frames, ignore_index=True) if metrics_frames else None
    )
    clients_all = (
        pd.concat(client_frames, ignore_index=True) if client_frames else None
    )
    return metrics_all, clients_all


def summarize(metrics: pd.DataFrame, clients: pd.DataFrame | None) -> pd.DataFrame:
    available = [metric for metric in METRICS if metric in metrics.columns]
    per_seed = (
        metrics.groupby(["dataset", "method", "seed"], as_index=False)[available]
        .mean()
    )
    if clients is not None and "macro_f1" in clients.columns:
        worst = (
            clients.groupby(["dataset", "method", "seed"], as_index=False)
            ["macro_f1"].min()
            .rename(columns={"macro_f1": "macro_f1_worst_client"})
        )
        per_seed = per_seed.merge(
            worst, on=["dataset", "method", "seed"], how="left"
        )
    per_seed["dataset"] = pd.Categorical(
        per_seed["dataset"], categories=DEFAULT_DATASETS, ordered=True
    )
    per_seed["method"] = pd.Categorical(
        per_seed["method"], categories=METHOD_ORDER, ordered=True
    )
    per_seed = per_seed.sort_values(["dataset", "method", "seed"])
    value_cols = [
        column for column in per_seed.columns
        if column not in {"dataset", "method", "seed"}
    ]
    grouped = per_seed.groupby(
        ["dataset", "method"], observed=True
    )[value_cols].agg(["mean", "std", "count"])
    grouped.columns = [
        f"{metric}_{stat}" if stat != "count" else f"{metric}_n"
        for metric, stat in grouped.columns
    ]
    grouped = grouped.reset_index()
    return per_seed, grouped


def _fmt(value, digits: int = 3) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "n/a"
    return f"{float(value):.{digits}f}"


def _mean_std(summary: pd.DataFrame, dataset: str, method: str, metric: str) -> str:
    row = summary[(summary["dataset"] == dataset) & (summary["method"] == method)]
    if row.empty:
        return "n/a"
    mean = row[f"{metric}_mean"].iloc[0]
    std = row[f"{metric}_std"].iloc[0]
    if pd.isna(mean):
        return "n/a"
    if pd.isna(std):
        return _fmt(mean)
    return f"{_fmt(mean)} $\\pm$ {_fmt(std)}"


def _comm_mb(summary: pd.DataFrame, dataset: str, method: str) -> str:
    row = summary[(summary["dataset"] == dataset) & (summary["method"] == method)]
    if row.empty or "communication_bytes_mean" not in row:
        return "n/a"
    value = row["communication_bytes_mean"].iloc[0]
    if pd.isna(value):
        return "--"
    return f"{float(value) / 1e6:.2f}"


def write_tables(summary: pd.DataFrame, args: argparse.Namespace) -> None:
    tables = Path(args.paper_dir) / "tables"
    tables.mkdir(parents=True, exist_ok=True)

    md_lines = [
        "# Main results (mean $\\pm$ std across seeds)",
        "",
        "| Dataset | Method | Macro-F1 | Attack recall | FPR | Accuracy | Comm (MB) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for dataset in DEFAULT_DATASETS:
        for method in METHOD_ORDER:
            if summary[(summary["dataset"] == dataset)
                       & (summary["method"] == method)].empty:
                continue
            md_lines.append(
                f"| {DATASET_LABELS[dataset]} | {METHOD_LABELS[method]} | "
                f"{_mean_std(summary, dataset, method, 'macro_f1')} | "
                f"{_mean_std(summary, dataset, method, 'attack_recall')} | "
                f"{_mean_std(summary, dataset, method, 'fpr')} | "
                f"{_mean_std(summary, dataset, method, 'accuracy')} | "
                f"{_comm_mb(summary, dataset, method)} |"
            )
    (tables / "main_results.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    tex = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Per-dataset intrusion-detection results (mean$\pm$std over seeds). "
        r"Communication is total model bytes exchanged during federated training.}",
        r"\label{tab:main-results}",
        r"\begin{tabular}{llcccc}",
        r"\toprule",
        r"Dataset & Method & Macro-F1 $\uparrow$ & Attack recall $\uparrow$ "
        r"& FPR $\downarrow$ & Accuracy $\uparrow$ \\",
        r"\midrule",
    ]
    for dataset in DEFAULT_DATASETS:
        rows = [
            method for method in METHOD_ORDER
            if not summary[(summary["dataset"] == dataset)
                           & (summary["method"] == method)].empty
        ]
        if not rows:
            continue
        for index, method in enumerate(rows):
            label = DATASET_LABELS[dataset] if index == 0 else ""
            tex.append(
                f"{label} & {METHOD_LABELS[method]} & "
                f"{_mean_std(summary, dataset, method, 'macro_f1')} & "
                f"{_mean_std(summary, dataset, method, 'attack_recall')} & "
                f"{_mean_std(summary, dataset, method, 'fpr')} & "
                f"{_mean_std(summary, dataset, method, 'accuracy')} \\\\"
            )
        tex.append(r"\midrule")
    if tex[-1] == r"\midrule":
        tex.pop()
    tex += [r"\bottomrule", r"\end{tabular}", r"\end{table*}"]
    (tables / "main_results.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")


def _history(args: argparse.Namespace, run_ids: dict[str, str]) -> pd.DataFrame | None:
    frames = []
    for dataset, run_id in run_ids.items():
        history = _read_csv(
            Path(args.output_dir) / "raw" / run_id / "training" / "training_history.csv"
        )
        if history is None:
            continue
        history = history.copy()
        history["dataset"] = dataset
        history["method"] = history["experiment_name"].map(method_name)
        frames.append(history)
    return pd.concat(frames, ignore_index=True) if frames else None


def make_figures(
    summary: pd.DataFrame, history: pd.DataFrame | None, args: argparse.Namespace
) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figures = Path(args.paper_dir) / "figures"
    figures.mkdir(parents=True, exist_ok=True)

    present_datasets = [
        dataset for dataset in DEFAULT_DATASETS
        if dataset in set(summary["dataset"].astype(str))
    ]
    present_methods = [
        method for method in METHOD_ORDER
        if method in set(summary["method"].astype(str))
    ]

    for metric in ("macro_f1", "attack_recall", "fpr", "accuracy"):
        fig, ax = plt.subplots(figsize=(max(6.0, 2.2 * len(present_datasets)), 4.0))
        width = 0.8 / max(1, len(present_methods))
        x = np.arange(len(present_datasets))
        for offset, method in enumerate(present_methods):
            means, stds = [], []
            for dataset in present_datasets:
                row = summary[(summary["dataset"].astype(str) == dataset)
                              & (summary["method"].astype(str) == method)]
                means.append(float(row[f"{metric}_mean"].iloc[0]) if not row.empty else np.nan)
                stds.append(float(row[f"{metric}_std"].iloc[0]) if not row.empty else 0.0)
            ax.bar(
                x + (offset - (len(present_methods) - 1) / 2) * width,
                means, width, yerr=np.nan_to_num(stds), capsize=2,
                label=METHOD_LABELS[method], color=METHOD_COLORS.get(method),
            )
        ax.set_xticks(x)
        ax.set_xticklabels([DATASET_LABELS[name] for name in present_datasets])
        ax.set_ylabel(metric.replace("_", " ").title())
        ax.set_title(f"{metric.replace('_', ' ').title()} by dataset and method")
        ax.legend(fontsize=7)
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        fig.savefig(figures / f"{metric}_by_dataset.png", dpi=200)
        plt.close(fig)

    if history is not None and "round" in history.columns:
        fed_methods = [
            method for method in ("fedavg_iid", "fedavg_non_iid", "fedprox_non_iid")
            if method in set(history["method"].astype(str))
        ]
        rounds = history.dropna(subset=["round"])
        rounds = rounds[rounds["method"].astype(str).isin(fed_methods)]
        if not rounds.empty:
            fig, axes = plt.subplots(
                1, max(1, len(present_datasets)),
                figsize=(4.2 * max(1, len(present_datasets)), 3.6),
                squeeze=False,
            )
            for ax, dataset in zip(axes[0], present_datasets):
                subset = rounds[rounds["dataset"] == dataset]
                for method in fed_methods:
                    curve = (
                        subset[subset["method"].astype(str) == method]
                        .groupby("round")["macro_f1"]
                        .agg(["mean", "std"])
                        .reset_index()
                    )
                    if curve.empty:
                        continue
                    ax.plot(curve["round"], curve["mean"],
                            label=METHOD_LABELS[method],
                            color=METHOD_COLORS.get(method))
                    ax.fill_between(
                        curve["round"],
                        curve["mean"] - curve["std"].fillna(0.0),
                        curve["mean"] + curve["std"].fillna(0.0),
                        alpha=0.15, color=METHOD_COLORS.get(method),
                    )
                ax.set_title(DATASET_LABELS[dataset])
                ax.set_xlabel("Round")
                ax.set_ylabel("Macro-F1")
                ax.grid(alpha=0.3)
                ax.legend(fontsize=6)
            fig.tight_layout()
            fig.savefig(figures / "convergence_macro_f1.png", dpi=200)
            plt.close(fig)

    fig, ax = plt.subplots(figsize=(max(6.0, 2.2 * len(present_datasets)), 4.0))
    fed_methods = [m for m in present_methods if m not in {"centralized", "local"}]
    width = 0.8 / max(1, len(fed_methods))
    x = np.arange(len(present_datasets))
    for offset, method in enumerate(fed_methods):
        values = []
        for dataset in present_datasets:
            row = summary[(summary["dataset"].astype(str) == dataset)
                          & (summary["method"].astype(str) == method)]
            value = row["communication_bytes_mean"].iloc[0] if not row.empty else np.nan
            values.append(float(value) / 1e6 if pd.notna(value) else 0.0)
        ax.bar(
            x + (offset - (len(fed_methods) - 1) / 2) * width, values, width,
            label=METHOD_LABELS[method], color=METHOD_COLORS.get(method),
        )
    ax.set_xticks(x)
    ax.set_xticklabels([DATASET_LABELS[name] for name in present_datasets])
    ax.set_ylabel("Total communication (MB)")
    ax.set_title("Federated communication cost")
    ax.legend(fontsize=7)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(figures / "communication_cost_by_dataset.png", dpi=200)
    plt.close(fig)


def write_draft(summary: pd.DataFrame, args: argparse.Namespace) -> None:
    paper_dir = Path(args.paper_dir)
    paper_dir.mkdir(parents=True, exist_ok=True)

    def cell(dataset: str, method: str, metric: str) -> str:
        text = _mean_std(summary, dataset, method, metric)
        return text.replace("$\\pm$", "±")

    def headline(metric: str) -> str:
        parts = []
        for dataset in DEFAULT_DATASETS:
            if summary[summary["dataset"] == dataset].empty:
                continue
            parts.append(
                f"{DATASET_LABELS[dataset]}: centralized "
                f"{cell(dataset, 'centralized', metric)}, FedAvg-IID "
                f"{cell(dataset, 'fedavg_iid', metric)}, FedAvg-Dirichlet "
                f"{cell(dataset, 'fedavg_non_iid', metric)}"
            )
        return "; ".join(parts) if parts else "results pending"

    lines = [
        "# Federated Intrusion Detection on Heterogeneous IoT Traffic: "
        "A Reproducible Per-Dataset Benchmark",
        "",
        "> Auto-generated draft. Review every number and claim before submission. "
        "Citations marked TODO must be completed by the authors.",
        "",
        "## Abstract",
        "",
        "Federated learning (FL) promises privacy-preserving intrusion detection "
        "for IoT networks, but published results are hard to compare because "
        "datasets, partitions, and preprocessing differ. We present a "
        "reproducible benchmark that trains and evaluates an identical MLP-based "
        "FL pipeline on three public IoT intrusion-detection datasets "
        "(CICIoT2023, DIAD-2024, DataSense-2025) under a fixed protocol: "
        f"{len(args.seeds or ([42] if args.quick else [42, 123, 2026]))} seeds, "
        f"{args.clients or 4} simulated clients, IID and Dirichlet "
        "non-IID partitions, and FedAvg versus FedProx. We report macro-F1, "
        "attack recall, false-positive rate, and communication cost. "
        f"Macro-F1 ({headline('macro_f1')}). "
        "The benchmark and all outputs are generated by a single command, "
        "making the comparison auditable and extensible.",
        "",
        "## 1. Introduction",
        "",
        "TODO (authors): motivate FL for IoT intrusion detection, the "
        "comparability problem, and the contribution of a one-command benchmark.",
        "",
        "## 2. Datasets",
        "",
        "| Dataset | Role in this study | Notes |",
        "|---|---|---|",
        "| CICIoT2023 | Independent benchmark | Per-flow features; random-row frozen splits. |",
        "| DIAD-2024 | Related-domain benchmark | Same UNB testbed/devices as CICIoT2023; "
        "not statistically independent (see threats to validity). |",
        "| DataSense-2025 | Independent benchmark | Window-aggregate features; different "
        "schema from the others. |",
        "",
        "The three processed datasets share **no** feature columns, so each is "
        "benchmarked separately with its own numeric feature set. No feature "
        "imputation across datasets is performed.",
        "",
        "## 3. Methodology",
        "",
        f"- Model: MLP with hidden sizes [128, 64], dropout 0.2, class weighting on.",
        f"- Clients: {args.clients or 4}; partitions: IID and Dirichlet "
        "(alpha = 0.5).",
        f"- Federated: {args.rounds or (2 if args.quick else 20)} rounds, "
        f"{args.local_epochs or (1 if args.quick else 2)} local epoch(s), "
        "FedAvg and FedProx (mu = 0.01).",
        f"- Centralized baseline: {args.centralized_epochs or (3 if args.quick else 40)} epochs.",
        "- Metrics: macro-F1 (primary, class-imbalance aware), attack recall, "
        "FPR, accuracy, MCC, ROC-AUC, PR-AUC; communication in model bytes.",
        "- Seeds: " + ", ".join(str(s) for s in (args.seeds or ([42] if args.quick else [42, 123, 2026]))) + ".",
        "",
        "## 4. Results",
        "",
        "See `paper/tables/main_results.tex` and `paper/figures/`.",
        "",
        "### 4.1 Main comparison",
        "",
        "| Dataset | Method | Macro-F1 | Attack recall | FPR | Accuracy |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for dataset in DEFAULT_DATASETS:
        for method in METHOD_ORDER:
            if summary[(summary["dataset"] == dataset)
                       & (summary["method"] == method)].empty:
                continue
            lines.append(
                f"| {DATASET_LABELS[dataset]} | {METHOD_LABELS[method]} | "
                f"{cell(dataset, method, 'macro_f1')} | "
                f"{cell(dataset, method, 'attack_recall')} | "
                f"{cell(dataset, method, 'fpr')} | "
                f"{cell(dataset, method, 'accuracy')} |"
            )

    lines += [
        "",
        "### 4.2 Observations",
        "",
        "- TODO (authors): interpret the centralized-to-federated gap and the "
        "IID-to-Dirichlet gap per dataset; relate the gap to class imbalance "
        "and client heterogeneity.",
        "- TODO (authors): discuss whether FedProx closes the Dirichlet gap.",
        "- TODO (authors): discuss communication cost versus accuracy.",
        "",
        "## 5. Discussion",
        "",
        "TODO (authors): implications for deploying FL-based IDS on "
        "resource-constrained IoT gateways, communication/round trade-offs, "
        "and non-IID robustness.",
        "",
        "## 6. Threats to Validity",
        "",
        "- **Dataset overlap.** DIAD-2024 and CICIoT2023 originate from the same "
        "UNB testbed and overlapping device/attack families. DIAD is therefore "
        "not an independent third domain; treat cross-dataset convergence as "
        "related evidence, not independent replication.",
        "- **Random-row splits.** The frozen processed splits are random row "
        "splits, not time- or session-based splits, so temporal leakage is "
        "possible and results are optimistic relative to a deployment setting.",
        "- **Simulation.** Clients are simulated on one machine; network delay, "
        "stragglers, and client failures are not modelled.",
        "- **Privacy.** No differential privacy or secure aggregation is applied; "
        "FL here protects raw-data locality only.",
        "- **No cross-dataset model.** Because the feature spaces differ, we do "
        "not train one model across datasets. Cross-dataset transfer with a "
        "shared schema is future work.",
        "",
        "## 7. Reproducibility",
        "",
        "All results are produced by:",
        "",
        "```bash",
        "python scripts/run_paper.py --config configs/paper.yaml",
        "```",
        "",
        "Per-dataset run ids and exact configurations are recorded in "
        "`paper/run_manifest.json` and `results/raw/<run_id>/config.yaml`.",
        "",
        "## References",
        "",
        "- CICIoT2023 dataset: https://www.unb.ca/cic/datasets/iotdataset-2023.html "
        "(TODO: cite the dataset paper).",
        "- DIAD-2024 dataset: https://www.unb.ca/cic/datasets/iot-diad-2024.html "
        "(TODO: cite the dataset paper).",
        "- DataSense-2025 dataset: https://cicresearch.ca/IOTDataset/Datasense/browse.php "
        "(TODO: cite the dataset paper).",
        "- TODO (authors): FedAvg (McMahan et al., 2017) and FedProx "
        "(Li et al., 2020) citations.",
        "",
    ]
    (paper_dir / "PAPER_DRAFT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT, text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def _resolve(path: str) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate


def main() -> int:
    os.chdir(PROJECT_ROOT)
    args = parse_args()
    args.config = str(_resolve(args.config))
    args.output_dir = str(_resolve(args.output_dir))
    args.paper_dir = str(_resolve(args.paper_dir))
    datasets = resolve_datasets(args.datasets)
    Path(args.paper_dir).mkdir(parents=True, exist_ok=True)
    Path(args.paper_dir, "results").mkdir(parents=True, exist_ok=True)

    run_ids, status = run_datasets(args, datasets)
    metrics, clients = collect_metrics(args, run_ids)
    if metrics is None:
        print("No metrics found. Nothing to aggregate.", file=sys.stderr)
        write_json(Path(args.paper_dir) / "run_manifest.json", {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "run_ids": run_ids, "status": status, "error": "no metrics",
        })
        return 1

    per_seed, summary = summarize(metrics, clients)
    results_dir = Path(args.paper_dir) / "results"
    per_seed.to_csv(results_dir / "per_seed_metrics.csv", index=False)
    summary.to_csv(results_dir / "summary_mean_std.csv", index=False)
    metrics.to_csv(results_dir / "all_metrics.csv", index=False)

    write_tables(summary, args)
    make_figures(summary, _history(args, run_ids), args)
    write_draft(summary, args)

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "config": str(Path(args.config).resolve()),
        "git_commit": _git_commit(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "datasets": datasets,
        "seeds": args.seeds or ([42] if args.quick else [42, 123, 2026]),
        "rounds": args.rounds or (2 if args.quick else 20),
        "clients": args.clients or 4,
        "local_epochs": args.local_epochs or (1 if args.quick else 2),
        "centralized_epochs": args.centralized_epochs or (3 if args.quick else 40),
        "quick": args.quick,
        "run_ids": run_ids,
        "status": status,
        "outputs": {
            "summary": str(results_dir / "summary_mean_std.csv"),
            "draft": str(Path(args.paper_dir) / "PAPER_DRAFT.md"),
            "table_tex": str(Path(args.paper_dir, "tables", "main_results.tex")),
            "figures": str(Path(args.paper_dir, "figures")),
        },
    }
    write_json(Path(args.paper_dir) / "run_manifest.json", manifest)

    print("\n=== done ===")
    for dataset in datasets:
        state = status.get(dataset, {}).get("state", "unknown")
        print(f"  {dataset:16s} {state}")
    print(f"  summary: {results_dir / 'summary_mean_std.csv'}")
    print(f"  draft:   {Path(args.paper_dir) / 'PAPER_DRAFT.md'}")
    failures = [name for name, info in status.items() if info.get("state") == "failed"]
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
