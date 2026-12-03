from __future__ import annotations

import csv
import json
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
import yaml

from flids.config import ConfigurationError
from flids.data import DatasetError, audit_datasets, discover_files, iter_table_chunks
from flids.federated import run_federated
from flids.model import build_model
from flids.partitions import partition_indices, partition_metadata
from flids.preprocessing import PreparedDataset, prepare_datasets
from flids.reproducibility import seed_everything, software_manifest, write_json
from flids.runtime import print_hardware_summary, validate_device
from flids.training import class_weights_from_labels, evaluate_model, train_model

METRIC_COLUMNS = [
    "run_id", "experiment_name", "algorithm", "dataset", "client_id",
    "partition_type", "seed", "round", "accuracy", "precision", "recall",
    "macro_f1", "weighted_f1", "attack_recall", "attack_precision", "attack_f1",
    "fpr", "fnr", "specificity", "balanced_accuracy", "mcc", "roc_auc", "pr_auc",
    "training_time_seconds", "evaluation_time_seconds", "communication_bytes",
    "processed_samples", "effective_batch_size", "precision_mode",
    "peak_gpu_memory_bytes", "checkpoint_size_bytes",
]


class ExperimentError(RuntimeError):
    """Raised when an experiment stage cannot complete without compromising validity."""


def new_run_id() -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{timestamp}-{uuid.uuid4().hex[:8]}"


def _dataset_inputs(config: dict[str, Any]) -> list[dict[str, Any]]:
    entries = config["datasets"].get("entries", {})
    items = []
    for name in config["datasets"]["enabled"]:
        entry = entries.get(name, {})
        path = Path(entry.get("path", Path(config["project"].get("data_dir", "data")) / "raw" / name))
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.exists():
            raise FileNotFoundError(
                f"Required dataset {name!r} is unavailable at {path}. "
                "Attach/download it or set datasets.entries.<name>.path."
            )
        items.append({
            "name": name,
            "path": path,
            "label_candidates": entry.get("label_columns"),
            "numeric_label_map": entry.get("numeric_label_map"),
            "label_rules": entry.get("label_rules"),
            "label_from_parent_directory": entry.get(
                "label_from_parent_directory", False
            ),
            "feature_mode": entry.get("feature_mode", "canonical"),
        })
    return items


def estimate_workload(config: dict[str, Any], samples_by_dataset: dict[str, int]) -> dict[str, Any]:
    seeds = config["reproducibility"]["seeds"]
    available_counts = [value for value in samples_by_dataset.values() if value is not None]
    total_samples = sum(available_counts) if len(available_counts) == len(samples_by_dataset) else None
    enabled_experiments = config["experiments"]
    enabled_names = [name for name, enabled in enabled_experiments.items() if enabled]
    dataset_count = len(samples_by_dataset)
    rounds = int(config["federated"]["rounds"])
    local_epochs = int(config["federated"]["local_epochs"])
    fraction = float(config["federated"]["client_fraction"])
    federated_count = sum(enabled_experiments.get(name, False) for name in (
        "fedavg_iid", "fedavg_non_iid", "fedprox_non_iid",
    ))
    federated_count += int(
        bool(enabled_experiments.get("multi_dataset", False)) and dataset_count > 1
    )
    local_epochs_total = int(config["training"]["centralized_epochs"])
    training_fraction = (
        1.0 - float(config["data"]["test_size"])
        - float(config["data"]["validation_size"])
    )
    training_rows = total_samples * training_fraction if total_samples is not None else None
    examples = (
        training_rows * local_epochs_total * (
            int(bool(enabled_experiments.get("centralized", False)))
            + int(bool(enabled_experiments.get("local", False)))
            + int(bool(enabled_experiments.get("cross_dataset", False)) and dataset_count > 1)
        )
        + training_rows * rounds * local_epochs * fraction * federated_count
    ) if training_rows is not None else None
    hidden = [int(value) for value in config["model"]["hidden_dimensions"]]
    input_dim = int(config["data"].get("estimated_input_features", 28))
    dimensions = [input_dim, *hidden, 2]
    parameter_count = sum((left + 1) * right for left, right in zip(dimensions, dimensions[1:]))
    return {
        "enabled_experiments": enabled_names,
        "estimated_training_runs": len(seeds) * (
            int(enabled_experiments.get("local", False)) * int(config["clients"]["num_clients"])
            + int(enabled_experiments.get("centralized", False))
            + federated_count
            + int(bool(enabled_experiments.get("cross_dataset", False)) and dataset_count > 1)
            * dataset_count
        ),
        "seed_count": len(seeds),
        "federated_algorithms_or_partitions": federated_count,
        "federated_rounds_per_run": rounds,
        "local_epochs_per_round": local_epochs,
        "estimated_training_examples_processed": int(examples) if examples is not None else None,
        "estimated_model_parameter_count": parameter_count,
        "estimated_checkpoint_bytes_per_federated_run": parameter_count * 4,
        "approximate_runtime_seconds": None,
        "runtime_note": "Runtime estimate requires a measured pilot on this hardware.",
        "sample_counts_used_for_estimate": samples_by_dataset,
    }


def _save_prepared(prepared: list[PreparedDataset], root: Path, seed: int) -> None:
    target_dir = root / "prepared" / f"seed_{seed}"
    target_dir.mkdir(parents=True, exist_ok=True)
    for data in prepared:
        arrays: dict[str, Any] = {
            "X_train": data.X_train, "y_train": data.y_train,
            "X_validation": data.X_validation, "y_validation": data.y_validation,
            "X_test": data.X_test, "y_test": data.y_test,
            "feature_names": np.asarray(data.feature_names, dtype=str),
            "source_datasets_train": np.asarray(data.source_datasets_train, dtype=str),
            "source_datasets_validation": np.asarray(data.source_datasets_validation, dtype=str),
            "source_datasets_test": np.asarray(data.source_datasets_test, dtype=str),
        }
        for target_name, (X, y) in data.cross_dataset_tests.items():
            arrays[f"cross_X_{target_name}"] = X
            arrays[f"cross_y_{target_name}"] = y
        np.savez(target_dir / f"{data.name}.npz", **arrays)
        write_json(target_dir / f"{data.name}_preparation.json", data.report)
    write_json(target_dir / "partition_schema.json", {
        "seed": seed,
        "feature_names": prepared[0].feature_names if prepared else [],
        "datasets": [item.name for item in prepared],
    })


def _load_prepared(root: Path, seed: int) -> list[dict[str, Any]]:
    target_dir = root / "prepared" / f"seed_{seed}"
    schema_path = target_dir / "partition_schema.json"
    if not schema_path.is_file():
        raise ExperimentError(f"Prepared data not found for seed {seed}; run --stage prepare first.")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    datasets = []
    for name in schema["datasets"]:
        path = target_dir / f"{name}.npz"
        with np.load(path, allow_pickle=False) as archive:
            data = {key: archive[key] for key in archive.files}
        data["name"] = name
        data["cross_tests"] = {}
        for key in data:
            if key.startswith("cross_X_"):
                target = key.removeprefix("cross_X_")
                data["cross_tests"][target] = (
                    data[key], data[f"cross_y_{target}"]
                )
        datasets.append(data)
    return datasets


def _combine(prepared: list[dict[str, Any]], split: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return (
        np.concatenate([item[f"X_{split}"] for item in prepared]),
        np.concatenate([item[f"y_{split}"] for item in prepared]),
        np.concatenate([item[f"source_datasets_{split}"] for item in prepared]),
    )


def _metric_record(
    run_id: str,
    experiment: str,
    algorithm: str,
    dataset: str,
    seed: int,
    metrics: dict[str, Any],
    training_time: float | None = None,
    client_id: str | None = None,
    partition: str | None = None,
    round_number: int | None = None,
    communication_bytes: int | None = None,
) -> dict[str, Any]:
    record = {column: None for column in METRIC_COLUMNS}
    record.update({
        "run_id": run_id, "experiment_name": experiment, "algorithm": algorithm,
        "dataset": dataset, "client_id": client_id, "partition_type": partition,
        "seed": seed, "round": round_number,
        "training_time_seconds": training_time,
        "communication_bytes": communication_bytes,
    })
    for key in METRIC_COLUMNS:
        if key in metrics:
            record[key] = metrics[key]
    return record


def _evaluate_model_per_dataset(
    run_id: str,
    experiment: str,
    algorithm: str,
    model: torch.nn.Module,
    prepared: list[dict[str, Any]],
    seed: int,
    device: torch.device,
    training_time: float | None = None,
    partition: str | None = None,
    communication_bytes: int | None = None,
) -> tuple[list[dict[str, Any]], dict[str, np.ndarray]]:


    rows = []
    matrices = {}
    for item in prepared:
        evaluation_started = time.perf_counter()
        metrics, prediction, probability = evaluate_model(
            model, item["X_test"], item["y_test"], device,
            batch_size=512,
            precision="fp32",
        )
        rows.append(_metric_record(
            run_id, experiment, algorithm, item["name"], seed, metrics,
            training_time, partition=partition, communication_bytes=communication_bytes,
        ))
        rows[-1]["evaluation_time_seconds"] = time.perf_counter() - evaluation_started
        matrices[item["name"]] = np.stack(
            (item["y_test"], prediction, probability), axis=1
        )
    return rows, matrices


def _train_stage(config: dict[str, Any], run_id: str, root: Path, device: torch.device) -> None:
    output = root / "training"
    output.mkdir(parents=True, exist_ok=True)
    metrics_rows: list[dict[str, Any]] = []
    history_rows: list[dict[str, Any]] = []
    client_rows: list[dict[str, Any]] = []
    communication_rows: list[dict[str, Any]] = []
    confusion_dir = root / "confusion"
    confusion_dir.mkdir(parents=True, exist_ok=True)
    seeds = [int(value) for value in config["reproducibility"]["seeds"]]
    for seed in seeds:
        seed_everything(seed, config["reproducibility"].get("deterministic", True))
        prepared = _load_prepared(root, seed)
        X_train, y_train, source_train = _combine(prepared, "train")
        X_validation, y_validation, _ = _combine(prepared, "validation")
        input_dim = X_train.shape[1]
        model_config = config["model"]

        def fresh_model() -> torch.nn.Module:
            seed_everything(seed, config["reproducibility"].get("deterministic", True))
            return build_model(input_dim, model_config["hidden_dimensions"], model_config["dropout"])

        num_clients = int(config["clients"]["num_clients"])
        client_specs = (
            ("iid", "iid"),
            ("dirichlet", "dirichlet"),
            ("dataset_based", "dataset_based"),
        )
        partitions = {
            method: partition_indices(
                y_train, num_clients, method=method, seed=seed,
                alpha=float(config["clients"]["dirichlet_alpha"]),
                source_datasets=source_train,
            )
            for method, _ in client_specs
            if method == "iid" or method == "dirichlet" or len(prepared) > 1
        }
        for method, indices in partitions.items():
            metadata = partition_metadata(
                indices, y_train, method, seed,
                float(config["clients"]["dirichlet_alpha"]), source_train,
            )
            write_json(root / "partitions" / f"{method}_seed{seed}.json", metadata)
        global_weights = (
            class_weights_from_labels(y_train, device)
            if config["training"].get("class_weighting", True) else None
        )

        def persistent_checkpoint(name: str) -> Path | None:
            if not config["project"].get("persist_dir"):
                return None
            return (
                Path(config["project"]["persist_dir"]) / "raw" / run_id
                / "checkpoints" / name
            )

        if config["experiments"].get("local", True):
            local_partition = partitions["dirichlet"]
            for client_id, rows in enumerate(local_partition):
                local_model = fresh_model()
                started = time.perf_counter()
                local_checkpoint = root / "checkpoints" / f"local_client_{client_id}_seed{seed}.pt"
                trained, telemetry = train_model(
                    local_model, X_train[rows], y_train[rows], config, device,
                    epochs=int(config["training"]["centralized_epochs"]),
                    seed=seed + client_id + 100,
                    class_weights=global_weights,
                    checkpoint_path=local_checkpoint,
                    resume=bool(config["federated"].get("resume", True)),
                    checkpoint_mirror_path=persistent_checkpoint(local_checkpoint.name),
                )
                elapsed = time.perf_counter() - started
                evaluation_rows, matrices = _evaluate_model_per_dataset(
                    run_id, f"local_client_{client_id}", "local",
                    trained, prepared, seed, device, elapsed, "dirichlet",
                )
                for row in evaluation_rows:
                    row["client_id"] = f"client_{client_id}"
                    row.update({
                        "processed_samples": telemetry["processed_samples"],
                        "effective_batch_size": telemetry["effective_batch_size"],
                        "precision_mode": telemetry["precision"],
                        "peak_gpu_memory_bytes": telemetry["peak_gpu_memory_bytes"],
                        "checkpoint_size_bytes": (
                            local_checkpoint.stat().st_size if local_checkpoint.exists() else None
                        ),
                    })
                metrics_rows.extend(evaluation_rows)
                client_rows.extend(evaluation_rows)
                history_rows.append({
                    "run_id": run_id, "seed": seed,
                    "experiment_name": f"local_client_{client_id}",
                    **telemetry,
                })
                for dataset, predictions in matrices.items():
                    np.savetxt(
                        confusion_dir / f"local_client_{client_id}_{dataset}_seed{seed}.csv",
                        predictions[:, :2], delimiter=",", header="y_true,y_pred",
                        comments="", fmt=["%d", "%d"],
                    )

        if config["experiments"].get("centralized", True):
            model = fresh_model()
            started = time.perf_counter()
            central_checkpoint = root / "checkpoints" / f"centralized_seed{seed}.pt"
            trained, telemetry = train_model(
                model, X_train, y_train, config, device,
                epochs=int(config["training"]["centralized_epochs"]), seed=seed + 1,
                class_weights=global_weights,
                checkpoint_path=central_checkpoint,
                resume=bool(config["federated"].get("resume", True)),
                checkpoint_mirror_path=persistent_checkpoint(central_checkpoint.name),
            )
            elapsed = time.perf_counter() - started
            rows, matrices = _evaluate_model_per_dataset(
                run_id, "centralized", "centralized", trained, prepared,
                seed, device, elapsed, "all",
            )
            metrics_rows.extend(rows)
            for row in rows:
                row.update({
                    "processed_samples": telemetry["processed_samples"],
                    "effective_batch_size": telemetry["effective_batch_size"],
                    "precision_mode": telemetry["precision"],
                    "peak_gpu_memory_bytes": telemetry["peak_gpu_memory_bytes"],
                    "checkpoint_size_bytes": (
                        central_checkpoint.stat().st_size if central_checkpoint.exists() else None
                    ),
                })
            for dataset, predictions in matrices.items():
                np.savetxt(
                    confusion_dir / f"centralized_{dataset}_seed{seed}.csv",
                    predictions[:, :2], delimiter=",", header="y_true,y_pred",
                    comments="", fmt=["%d", "%d"],
                )
            history_rows.append({
                "run_id": run_id, "seed": seed, "experiment_name": "centralized",
                **telemetry,
            })

        fed_experiments = []
        if config["experiments"].get("fedavg_iid", True):
            fed_experiments.append(("fedavg_iid", "fedavg", "iid"))
        if config["experiments"].get("fedavg_non_iid", True):
            fed_experiments.append(("fedavg_non_iid", "fedavg", "dirichlet"))
        if config["experiments"].get("fedprox_non_iid", True):
            fed_experiments.append(("fedprox_non_iid", "fedprox", "dirichlet"))
        if config["experiments"].get("multi_dataset", True) and len(prepared) > 1:
            fed_experiments.append(("fedavg_dataset_based", "fedavg", "dataset_based"))
        for name, algorithm, partition_type in fed_experiments:
            if partition_type not in partitions:
                continue
            client_data = [
                (X_train[index], y_train[index]) for index in partitions[partition_type]
            ]
            model = fresh_model()
            checkpoint = root / "checkpoints" / f"{name}_seed{seed}.pt"
            mirror_checkpoint = None
            if config["project"].get("persist_dir"):
                mirror_checkpoint = (
                    Path(config["project"]["persist_dir"]) / "raw" / run_id
                    / "checkpoints" / f"{name}_seed{seed}.pt"
                )
            trained, history, comm = run_federated(
                model, client_data, X_validation, y_validation, config, device,
                algorithm, seed, checkpoint,
                resume=bool(config["federated"].get("resume", True)),
                checkpoint_mirror_path=mirror_checkpoint,
            )
            history_rows.extend({
                "run_id": run_id, "seed": seed, "experiment_name": name,
                **record,
            } for record in history)
            rows, matrices = _evaluate_model_per_dataset(
                run_id, name, algorithm, trained, prepared, seed, device,
                sum(float(row["client_training_time_seconds"]) for row in history),
                partition_type, comm["total_communication_bytes"],
            )
            metrics_rows.extend(rows)
            for row in rows:
                row.update({
                    "processed_samples": sum(item["processed_samples"] for item in history),
                    "effective_batch_size": min(item["effective_batch_size"] for item in history),
                    "precision_mode": history[-1]["precision"] if history else "fp32",
                    "peak_gpu_memory_bytes": (
                        max(
                            (item["peak_gpu_memory_bytes"] or 0 for item in history),
                            default=0,
                        ) or None
                    ),
                    "checkpoint_size_bytes": (
                        checkpoint.stat().st_size if checkpoint.exists() else None
                    ),
                })
            X_test, y_test, source_test = _combine(prepared, "test")
            client_test_partitions = partition_indices(
                y_test, num_clients, method=partition_type, seed=seed + 99_999,
                alpha=float(config["clients"]["dirichlet_alpha"]),
                source_datasets=source_test,
            )
            for client_id, test_rows in enumerate(client_test_partitions):
                client_metrics, _, _ = evaluate_model(
                    trained, X_test[test_rows], y_test[test_rows], device,
                    precision="fp32",
                )
                client_rows.append(_metric_record(
                    run_id, name, algorithm, "client_test_partition", seed,
                    client_metrics, partition=partition_type,
                    client_id=f"client_{client_id}",
                    communication_bytes=comm["total_communication_bytes"],
                ))
            communication_rows.append({
                "run_id": run_id, "seed": seed, "experiment_name": name,
                "algorithm": algorithm, "partition_type": partition_type,
                **comm,
                "communication_convention": (
                    "Per selected client per round: one full model state download "
                    "and one full model state upload; protocol overhead excluded."
                ),
            })
            for dataset, predictions in matrices.items():
                np.savetxt(
                    confusion_dir / f"{name}_{dataset}_seed{seed}.csv",
                    predictions[:, :2], delimiter=",", header="y_true,y_pred",
                    comments="", fmt=["%d", "%d"],
                )

        if config["experiments"].get("cross_dataset", True) and len(prepared) > 1:
            for source in prepared:
                model = fresh_model()
                cross_checkpoint = root / "checkpoints" / (
                    f"cross_source_{source['name']}_seed{seed}.pt"
                )
                trained, telemetry = train_model(
                    model,
                    source["X_train"],
                    source["y_train"],
                    config,
                    device,
                    epochs=int(config["training"]["centralized_epochs"]),
                    seed=seed + 10_000,
                    checkpoint_path=cross_checkpoint,
                    resume=bool(config["federated"].get("resume", True)),
                    checkpoint_mirror_path=persistent_checkpoint(cross_checkpoint.name),
                )
                for target_name, (X_target, y_target) in source["cross_tests"].items():
                    cross_metrics, prediction, probability = evaluate_model(
                        trained, X_target, y_target, device, precision="fp32"
                    )
                    metrics_rows.append(_metric_record(
                        run_id, f"cross_{source['name']}_to_{target_name}",
                        "centralized_source_only", target_name, seed, cross_metrics,
                        float(telemetry["training_time_seconds"]), partition="source_only",
                    ))
                    metrics_rows[-1].update({
                        "processed_samples": telemetry["processed_samples"],
                        "effective_batch_size": telemetry["effective_batch_size"],
                        "precision_mode": telemetry["precision"],
                        "peak_gpu_memory_bytes": telemetry["peak_gpu_memory_bytes"],
                        "checkpoint_size_bytes": (
                            cross_checkpoint.stat().st_size if cross_checkpoint.exists() else None
                        ),
                    })
                    np.savetxt(
                        confusion_dir / f"cross_{source['name']}_to_{target_name}_seed{seed}.csv",
                        np.column_stack((y_target, prediction)), delimiter=",",
                        header="y_true,y_pred", comments="", fmt=["%d", "%d"],
                    )

    _write_csv(output / "metrics.csv", metrics_rows)
    _write_csv(output / "per_client_metrics.csv", client_rows)
    _write_csv(output / "per_dataset_metrics.csv", metrics_rows)
    _write_csv(output / "training_history.csv", history_rows)
    _write_csv(output / "communication_cost.csv", communication_rows)
    output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        columns=["stage", "experiment_name", "status", "error_type", "error", "at_utc"]
    ).to_csv(output / "failed_experiments.csv", index=False)
    write_json(output / "experiment_summary.json", {
        "run_id": run_id,
        "completed_experiment_rows": len(metrics_rows),
        "failed_experiments": [],
        "seeds": seeds,
    })


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    columns = list(dict.fromkeys(key for row in rows for key in row))
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False)


def _evaluate_stage(config: dict[str, Any], run_id: str, root: Path) -> None:
    training_dir = root / "training"
    metrics_path = training_dir / "metrics.csv"
    if not metrics_path.is_file():
        raise ExperimentError("No training metrics exist; run --stage train first.")
    metrics = pd.read_csv(metrics_path)
    if metrics.empty:
        raise ExperimentError("Training metrics are empty.")
    metrics.to_csv(training_dir / "per_dataset_metrics.csv", index=False)
    grouped = (
        metrics.groupby(["experiment_name", "algorithm", "dataset"], dropna=False)
        .agg(
            macro_f1_mean=("macro_f1", "mean"),
            macro_f1_std=("macro_f1", "std"),
            attack_recall_mean=("attack_recall", "mean"),
            fpr_mean=("fpr", "mean"),
            seeds=("seed", "nunique"),
        )
        .reset_index()
    )
    grouped.to_csv(training_dir / "experiment_summary.csv", index=False)
    client_path = training_dir / "per_client_metrics.csv"
    if client_path.is_file() and client_path.stat().st_size:
        clients = pd.read_csv(client_path)
        if not clients.empty:
            client_summary = (
                clients.groupby(["experiment_name", "dataset"], dropna=False)
                .agg(
                    macro_f1_mean=("macro_f1", "mean"),
                    macro_f1_std=("macro_f1", "std"),
                    macro_f1_worst=("macro_f1", "min"),
                    attack_recall_mean=("attack_recall", "mean"),
                    fpr_mean=("fpr", "mean"),
                    clients=("client_id", "nunique"),
                )
                .reset_index()
            )
            client_summary.to_csv(training_dir / "client_summary.csv", index=False)


def _report_stage(config: dict[str, Any], run_id: str, root: Path) -> None:
    from flids.reporting import generate_report_and_plots

    generate_report_and_plots(config, run_id, root)


def run_stage(
    config: dict[str, Any],
    stage: str,
    run_id: str | None = None,
    dry_run: bool = False,
) -> str:
    if stage not in {"audit", "prepare", "train", "evaluate", "report", "all"}:
        raise ConfigurationError(f"Unknown stage: {stage}")
    selected_run = run_id or new_run_id()
    output_root = Path(config["project"]["output_dir"]) / "raw" / selected_run
    output_root.mkdir(parents=True, exist_ok=True)
    config_copy = output_root / "config.yaml"
    config_copy.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    write_json(output_root / "environment.json", software_manifest(config, int(config["project"]["seed"])))
    device, hardware = validate_device(config["environment"].get("device", "auto"))
    from flids.runtime import validate_training_device
    try:
        validation = validate_training_device(device)
    except (RuntimeError, AssertionError) as error:
        if device.type != "cuda":
            raise
        hardware["cuda_mlp_validation_error"] = str(error)
        device = torch.device("cpu")
        hardware["device"] = "cpu"
        validation = validate_training_device(device)
    if config["environment"].get("mixed_precision", True) and not validation["mixed_precision_safe"]:
        config["environment"]["mixed_precision"] = False
        config_copy.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        hardware["mixed_precision_fallback"] = (
            "Disabled after preflight validation; FP32 will be used."
        )
    write_json(
        output_root / "environment.json",
        software_manifest(config, int(config["project"]["seed"])),
    )
    write_json(output_root / "device_validation.json", validation)
    print_hardware_summary(hardware)
    if device.type == "cpu":
        torch.set_num_threads(max(1, int(config["environment"].get("cpu_threads", 1))))
    if dry_run:
        counts: dict[str, int | None] = {}
        for item in config["datasets"]["enabled"]:
            entry = config["datasets"].get("entries", {}).get(item, {})
            path = Path(
                entry.get(
                    "path",
                    Path(config["project"].get("data_dir", "data")) / "raw" / item,
                )
            )
            if not path.is_absolute():
                path = Path.cwd() / path
            rows = entry.get("estimated_rows")
            if rows is None and path.exists():
                files = discover_files(path)
                rows = sum(
                    len(chunk)
                    for file_path in files
                    for chunk in iter_table_chunks(
                        file_path, int(config["data"]["chunk_size"])
                    )
                )
            sample_limit = (
                config["data"].get("explicit_sample_rows")
                or config["data"].get("max_rows_per_dataset")
            )
            counts[item] = (
                min(int(rows), int(sample_limit))
                if rows is not None and sample_limit is not None
                else (int(rows) if rows is not None else None)
            )
        estimate = estimate_workload(config, counts)
        print(json.dumps(estimate, indent=2))
        write_json(output_root / "dry_run.json", estimate)
        return selected_run

    stages = ["audit", "prepare", "train", "evaluate", "report"] if stage == "all" else [stage]
    failures: list[dict[str, Any]] = []
    for current in stages:
        stage_file = output_root / f"stage_{current}.json"
        if run_id and stage == "all" and stage_file.is_file():
            saved_stage = json.loads(stage_file.read_text(encoding="utf-8"))
            if saved_stage.get("status") == "completed":
                print(f"Skipping completed stage: {current}")
                continue
        previous_failures_path = output_root / "failed_experiments.json"
        if previous_failures_path.is_file():
            previous_failures = json.loads(previous_failures_path.read_text(encoding="utf-8"))
            remaining_failures = [
                item for item in previous_failures if item.get("stage") != current
            ]
            if remaining_failures:
                write_json(previous_failures_path, remaining_failures)
            else:
                previous_failures_path.unlink()
        try:
            if current == "audit":
                audit = audit_datasets(config)
                write_json(output_root / "dataset_audit.json", audit)
                missing = audit["compatibility"]["missing_or_failed_datasets"]
                if missing:
                    raise ExperimentError(f"Dataset audit incomplete: {missing}")
                if len(config["datasets"]["enabled"]) > 1 and not audit["compatibility"]["cross_dataset_compatible"]:
                    raise ExperimentError(
                        "Cross-dataset compatibility is not verified. See "
                        "results/reports/dataset_profile.md and confirm shared features."
                    )
            elif current == "prepare":
                inputs = _dataset_inputs(config)
                for seed in config["reproducibility"]["seeds"]:
                    prepared = prepare_datasets(
                        inputs, config, output_root / "artifacts" / f"seed_{seed}", int(seed)
                    )
                    _save_prepared(prepared, output_root, int(seed))
                    write_json(output_root / "preparation" / f"seed_{seed}.json", {
                        item.name: item.report for item in prepared
                    })
            elif current == "train":
                _train_stage(config, selected_run, output_root, device)
            elif current == "evaluate":
                _evaluate_stage(config, selected_run, output_root)
            elif current == "report":
                _report_stage(config, selected_run, output_root)
            write_json(stage_file, {"stage": current, "status": "completed", "at_utc": datetime.now(timezone.utc).isoformat()})
            persist_dir = config["project"].get("persist_dir")
            if persist_dir:
                persistent_root = Path(persist_dir)
                destination = persistent_root / "raw" / selected_run
                shutil.copytree(output_root, destination, dirs_exist_ok=True)
                for relative in (
                    Path("reports") / "FINAL_EXPERIMENT_REPORT.md",
                    Path("reports") / "dataset_profile.md",
                ):
                    source = Path(config["project"]["output_dir"]) / relative
                    if source.is_file():
                        target = persistent_root / relative
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(source, target)
                manifest = Path(config["project"].get("data_dir", "data")) / "metadata" / "dataset_manifest.json"
                if manifest.is_file():
                    target = persistent_root / "metadata" / "dataset_manifest.json"
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(manifest, target)
        except Exception as error:
            failure = {
                "stage": current,
                "status": "failed",
                "error_type": type(error).__name__,
                "error": str(error),
                "at_utc": datetime.now(timezone.utc).isoformat(),
            }
            failures.append(failure)
            write_json(stage_file, failure)
            write_json(output_root / "failed_experiments.json", failures)
            print(f"ERROR: stage {current} failed: {error}")
            raise
    return selected_run

