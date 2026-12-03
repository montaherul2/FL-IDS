from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from flids.reproducibility import write_json


def _save(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def _barplot(
    frame: pd.DataFrame,
    category: str,
    value: str,
    title: str,
    ylabel: str,
    path: Path,
    hue: str | None = None,
) -> None:
    if frame.empty or value not in frame or category not in frame:
        return
    data = frame.dropna(subset=[value]).copy()
    if data.empty:
        return
    width = max(7.0, min(14.0, 0.8 * data[category].nunique() + 4))
    fig, axis = plt.subplots(figsize=(width, 5))
    sns.barplot(data=data, x=category, y=value, hue=hue, ax=axis, errorbar=None)
    axis.set(title=title, xlabel=category.replace("_", " ").title(), ylabel=ylabel)
    axis.tick_params(axis="x", rotation=25)
    axis.grid(axis="y", alpha=0.25)
    _save(fig, path)


def generate_report_and_plots(config: dict[str, Any], run_id: str, root: str | Path) -> None:
    run_root = Path(root)
    training_dir = run_root / "training"
    figure_dir = run_root / "figures"
    table_dir = run_root / "tables"
    report_dir = Path(config["project"]["output_dir"]) / "reports"
    root_results = Path(config["project"]["output_dir"])
    root_raw = root_results / "raw"
    root_tables = root_results / "tables"
    root_aggregated = root_results / "aggregated"
    root_figures = root_results / "figures" / run_id
    table_dir.mkdir(parents=True, exist_ok=True)
    figure_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    root_tables.mkdir(parents=True, exist_ok=True)
    root_aggregated.mkdir(parents=True, exist_ok=True)
    root_figures.mkdir(parents=True, exist_ok=True)
    metrics_path = training_dir / "metrics.csv"
    metrics = pd.read_csv(metrics_path) if metrics_path.exists() and metrics_path.stat().st_size else pd.DataFrame()
    if metrics.empty:
        raise ValueError(f"No experiment metrics found for run {run_id}; cannot produce a findings report.")

    summary = (
        metrics.groupby(["experiment_name", "algorithm", "dataset"], dropna=False)
        .agg(
            macro_f1_mean=("macro_f1", "mean"),
            macro_f1_std=("macro_f1", "std"),
            attack_recall_mean=("attack_recall", "mean"),
            fpr_mean=("fpr", "mean"),
            accuracy_mean=("accuracy", "mean"),
            seeds=("seed", "nunique"),
        )
        .reset_index()
    )
    summary.to_csv(table_dir / "experiment_summary.csv", index=False)
    summary.to_csv(training_dir / "experiment_summary.csv", index=False)
    successful_run_roots = []
    for candidate in sorted(root_raw.iterdir()) if root_raw.is_dir() else []:
        if not candidate.is_dir():
            continue
        report_status = candidate / "stage_report.json"
        train_status = candidate / "stage_train.json"
        if not report_status.is_file() or not train_status.is_file():
            continue
        report_complete = json.loads(report_status.read_text(encoding="utf-8")).get("status") == "completed"
        training_complete = json.loads(train_status.read_text(encoding="utf-8")).get("status") == "completed"
        is_current_run = candidate.resolve() == run_root.resolve()
        if training_complete and (report_complete or is_current_run):
            successful_run_roots.append(candidate)
    aggregate_frames: dict[str, list[pd.DataFrame]] = {}
    source_files = {
        "metrics.csv": "metrics",
        "per_client_metrics.csv": "per_client_metrics",
        "per_dataset_metrics.csv": "per_dataset_metrics",
        "communication_cost.csv": "communication_cost",
        "training_history.csv": "training_history",
        "experiment_summary.csv": "experiment_summary",
        "client_summary.csv": "client_summary",
    }
    for candidate in successful_run_roots:
        for filename, key in source_files.items():
            file_path = candidate / "training" / filename
            if file_path.is_file() and file_path.stat().st_size:
                aggregate_frames.setdefault(key, []).append(pd.read_csv(file_path))
    for key, frames in aggregate_frames.items():
        combined = pd.concat(frames, ignore_index=True, sort=False)
        if key == "metrics":
            combined.to_csv(root_raw / "metrics.csv", index=False)
        target_directory = root_tables if key == "experiment_summary" else root_raw
        target_directory.mkdir(parents=True, exist_ok=True)
        filename = f"{key}.csv"
        combined.to_csv(target_directory / filename, index=False)
        if key in {"experiment_summary", "client_summary"}:
            combined.to_csv(root_aggregated / filename, index=False)
    failures = []
    for candidate in sorted(root_raw.iterdir()) if root_raw.is_dir() else []:
        failure_path = candidate / "failed_experiments.json" if candidate.is_dir() else None
        if failure_path and failure_path.is_file():
            failures.extend(json.loads(failure_path.read_text(encoding="utf-8")))
    failure_frame = pd.DataFrame(
        failures, columns=["stage", "status", "error_type", "error", "at_utc"]
    )
    failure_frame.to_csv(root_raw / "failed_experiments.csv", index=False)

    audit_path = run_root / "dataset_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.is_file() else {}
    if audit.get("profiles"):
        distribution_rows = []
        for dataset, profile in audit["profiles"].items():
            distribution_rows.extend(
                {"dataset": dataset, "label": label, "count": count}
                for label, count in profile["class_distribution"].items()
            )
        distribution = pd.DataFrame(distribution_rows)
        if not distribution.empty:
            fig, axis = plt.subplots(figsize=(9, 5))
            sns.barplot(data=distribution, x="label", y="count", hue="dataset", ax=axis)
            sampled = any(
                profile.get("class_distribution_scope") == "sampled"
                for profile in audit["profiles"].values()
            )
            axis.set(
                title="Dataset class distribution",
                xlabel="Original label",
                ylabel="Sampled rows" if sampled else "Rows",
            )
            axis.tick_params(axis="x", rotation=30)
            _save(fig, figure_dir / "dataset_class_distribution.png")

    for path in sorted((run_root / "partitions").glob("*.json")):
        partition = json.loads(path.read_text(encoding="utf-8"))
        rows = []
        for client in partition:
            rows.extend(
                {"client_id": client["client_id"], "class": label, "count": count}
                for label, count in client["class_distribution"].items()
            )
        frame = pd.DataFrame(rows)
        if not frame.empty:
            fig, axis = plt.subplots(figsize=(8, 5))
            sns.barplot(data=frame, x="client_id", y="count", hue="class", ax=axis)
            axis.set(
                title=f"Client class distribution — {path.stem.split('_seed')[0]}",
                xlabel="Client", ylabel="Training rows",
            )
            _save(fig, figure_dir / f"client_distribution_{path.stem}.png")

    grouped = (
        metrics.groupby(["experiment_name", "dataset"], dropna=False)
        .agg(
            macro_f1=("macro_f1", "mean"),
            attack_recall=("attack_recall", "mean"),
            fpr=("fpr", "mean"),
        )
        .reset_index()
    )
    for metric, title, ylabel in (
        ("macro_f1", "Macro-F1 by experiment", "Macro-F1"),
        ("attack_recall", "Attack recall by experiment", "Attack recall"),
        ("fpr", "False-positive rate by experiment", "FPR"),
    ):
        _barplot(grouped, "experiment_name", metric, title, ylabel,
                 figure_dir / f"{metric}_comparison.png", hue="dataset")
    _barplot(grouped, "dataset", "macro_f1", "Per-dataset Macro-F1", "Macro-F1",
             figure_dir / "per_dataset_performance.png", hue="experiment_name")

    if "per_client_metrics.csv" in {p.name for p in training_dir.glob("*.csv")}:
        client_path = training_dir / "per_client_metrics.csv"
        clients = pd.read_csv(client_path) if client_path.stat().st_size else pd.DataFrame()
        if not clients.empty and "client_id" in clients:
            client_summary_path = training_dir / "client_summary.csv"
            if client_summary_path.is_file():
                client_summary = pd.read_csv(client_summary_path)
                client_summary.to_csv(table_dir / "per_client_summary.csv", index=False)
                _barplot(
                    client_summary, "experiment_name", "macro_f1_worst",
                    "Worst-client Macro-F1", "Worst-client Macro-F1",
                    figure_dir / "worst_client_performance.png", hue="dataset",
                )

    history_path = training_dir / "training_history.csv"
    if history_path.exists() and history_path.stat().st_size:
        history = pd.read_csv(history_path)
        if {"round", "macro_f1", "experiment_name"}.issubset(history.columns):
            convergence = history.dropna(subset=["round", "macro_f1"])
            if not convergence.empty:
                fig, axis = plt.subplots(figsize=(8, 5))
                sns.lineplot(
                    data=convergence, x="round", y="macro_f1",
                    hue="experiment_name", estimator="mean", errorbar=None, ax=axis,
                )
                axis.set(title="Federated validation convergence", xlabel="Round",
                         ylabel="Validation macro-F1")
                axis.grid(alpha=0.25)
                _save(fig, figure_dir / "convergence.png")
        for field, filename, title, ylabel in (
            ("communication_bytes", "communication_cost.png", "Estimated model communication", "Bytes"),
            ("training_time_seconds", "training_time.png", "Training time", "Seconds"),
        ):
            if field in history:
                aggregate = history.groupby("experiment_name")[field].sum().reset_index()
                _barplot(aggregate, "experiment_name", field, title, ylabel, figure_dir / filename)

    confusion_dir = run_root / "confusion"
    confusion_files = sorted(confusion_dir.glob("*.csv")) if confusion_dir.exists() else []
    for file in confusion_files:
        frame = pd.read_csv(file)
        if not {"y_true", "y_pred"}.issubset(frame.columns):
            raise ValueError(f"Malformed confusion-matrix file: {file}")
        matrix = pd.crosstab(
            frame["y_true"], frame["y_pred"], rownames=["True"], colnames=["Predicted"],
            dropna=False,
        ).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
        fig, axis = plt.subplots(figsize=(4.5, 4))
        sns.heatmap(matrix, annot=True, fmt="d", cmap="Blues", cbar=False, ax=axis)
        axis.set(title=file.stem, xlabel="Predicted class", ylabel="True class")
        _save(fig, figure_dir / f"confusion_{file.stem}.png")

    cross = metrics[metrics["experiment_name"].astype(str).str.startswith("cross_")]
    if not cross.empty:
        pivot = cross.pivot_table(
            index="experiment_name", columns="dataset", values="macro_f1", aggfunc="mean"
        )
        fig, axis = plt.subplots(figsize=(8, max(4, len(pivot) * 0.6)))
        sns.heatmap(pivot, annot=True, fmt=".3f", vmin=0, vmax=1, cmap="viridis", ax=axis)
        axis.set(title="Cross-dataset generalization (macro-F1)")
        _save(fig, figure_dir / "cross_dataset_heatmap.png")

    failed_path = run_root / "failed_experiments.json"
    failures = json.loads(failed_path.read_text(encoding="utf-8")) if failed_path.is_file() else []
    audit_compatibility = audit.get("compatibility", {})
    best = summary.sort_values("macro_f1_mean", ascending=False).head(1)
    best_text = (
        f"- Highest observed mean macro-F1 row: `{best.iloc[0]['experiment_name']}` on "
        f"`{best.iloc[0]['dataset']}` ({best.iloc[0]['macro_f1_mean']:.4f}); "
        "this is descriptive for this run, not evidence of general superiority."
        if not best.empty else "- No best-performing row could be identified."
    )
    report = [
        "# Final experiment report",
        "",
        f"- Run ID: `{run_id}`",
        f"- Seeds configured: `{config['reproducibility']['seeds']}`",
        f"- Dataset audit compatibility: `{audit_compatibility.get('cross_dataset_compatible', 'not recorded')}`",
        "- Federated clients are simulations; communication is estimated parameter bytes, not measured network traffic.",
        "- No differential-privacy guarantee is implemented or claimed.",
        "",
        "## Dataset audit",
        "",
    ]
    for name, profile in audit.get("profiles", {}).items():
        row_summary = (
            f"{profile['rows']:,} rows"
            if profile["rows"] is not None
            else (
                f"{profile['sampled_rows']:,} sampled rows "
                f"(up to {profile['sample_rows_per_file']:,} per file)"
            )
        )
        distribution_scope = (
            "label distribution"
            if profile["class_distribution_scope"] == "full"
            else "sampled label distribution"
        )
        report.append(
            f"- `{name}`: {row_summary}, {profile['columns']} columns; "
            f"{distribution_scope} `{json.dumps(profile['class_distribution'], sort_keys=True)}`."
        )
    if not audit.get("profiles"):
        report.append("- No dataset profile was stored.")
    if summary.empty:
        summary_markdown = "No result rows."
    else:
        headers = list(summary.columns)
        summary_markdown = (
            "| " + " | ".join(headers) + " |\n"
            + "| " + " | ".join(["---"] * len(headers)) + " |\n"
            + "\n".join(
                "| " + " | ".join(str(value) for value in row) + " |"
                for row in summary.itertuples(index=False, name=None)
            )
        )
    report += [
        "",
        "## Experiment configuration",
        "",
        f"- Model: MLP hidden widths `{config['model']['hidden_dimensions']}`, "
        f"dropout `{config['model']['dropout']}`.",
        f"- Batch size `{config['training']['batch_size']}`, federated rounds "
        f"`{config['federated']['rounds']}`, local epochs "
        f"`{config['federated']['local_epochs']}`.",
        f"- Runtime environment: `{(run_root / 'environment.json').read_text(encoding='utf-8')[:300]}`",
        "",
        "## Completed results",
        "",
        summary_markdown,
        "",
        best_text,
        "",
        "## Failures",
        "",
        json.dumps(failures, indent=2) if failures else "No stage failures were recorded.",
        "",
        "## Limitations",
        "",
        "- Check the dataset profile and mapping report before interpreting cross-dataset results.",
        "- Random row splits are reported when source-file grouping is not feasible; they may overestimate generalization.",
        "- Local preprocessing is fitted only on each dataset's training split; target test rows are transformed using the source-fitted transformer for cross-dataset tests.",
        "- A simulated FL setting does not establish real-device performance, privacy, or network latency.",
        "",
        "## Reproducibility and artifacts",
        "",
        f"- Configuration: `results/raw/{run_id}/config.yaml`",
        f"- Raw metrics: `results/raw/{run_id}/training/metrics.csv`",
        f"- Figures: `results/raw/{run_id}/figures/`",
        f"- Checkpoints: `results/raw/{run_id}/checkpoints/`",
        "",
    ]
    report_path = report_dir / "FINAL_EXPERIMENT_REPORT.md"
    report_path.write_text("\n".join(report), encoding="utf-8")
    shutil.copyfile(report_path, run_root / "FINAL_EXPERIMENT_REPORT.md")
    root_figures.mkdir(parents=True, exist_ok=True)
    for figure in figure_dir.glob("*.png"):
        shutil.copy2(figure, root_figures / figure.name)
    root_tables.mkdir(parents=True, exist_ok=True)
    shutil.copy2(table_dir / "experiment_summary.csv", root_tables / "experiment_summary.csv")
    write_json(run_root / "report_manifest.json", {
        "run_id": run_id,
        "report_path": str(report_path),
        "figure_files": [str(path) for path in sorted(figure_dir.glob("*.png"))],
        "summary_csv": str(table_dir / "experiment_summary.csv"),
    })
