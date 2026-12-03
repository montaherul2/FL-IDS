from __future__ import annotations

import copy
import os
import shutil
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn

from flids.model import serialized_state_size_bytes
from flids.training import class_weights_from_labels, evaluate_model, train_model


def fedavg(
    client_states: list[dict[str, torch.Tensor]],
    sample_counts: list[int],
) -> dict[str, torch.Tensor]:
    if not client_states or len(client_states) != len(sample_counts):
        raise ValueError("One positive sample count is required for every client state.")
    if any(count <= 0 for count in sample_counts):
        raise ValueError("Client sample counts must be positive.")
    keys = tuple(client_states[0])
    if any(tuple(state) != keys for state in client_states):
        raise ValueError("Client parameter keys/order differ.")
    total = sum(sample_counts)
    aggregated: dict[str, torch.Tensor] = {}
    for key in keys:
        tensors = [state[key] for state in client_states]
        if any(tensor.shape != tensors[0].shape for tensor in tensors[1:]):
            raise ValueError(f"Client parameter shape mismatch for {key}.")
        if tensors[0].is_floating_point():
            output = torch.zeros_like(tensors[0], dtype=torch.float64)
            for tensor, count in zip(tensors, sample_counts):
                output.add_(tensor.detach().to(dtype=torch.float64), alpha=count / total)
            aggregated[key] = output.to(dtype=tensors[0].dtype)
        else:
            aggregated[key] = tensors[0].detach().clone()
    return aggregated


def proximal_objective(
    task_loss: torch.Tensor,
    parameters: dict[str, torch.Tensor],
    global_parameters: dict[str, torch.Tensor],
    mu: float,
) -> torch.Tensor:
    if mu < 0:
        raise ValueError("mu must be non-negative.")
    penalty = task_loss.new_zeros(())
    for name, parameter in parameters.items():
        if name in global_parameters:
            penalty = penalty + torch.sum(
                (parameter - global_parameters[name].detach().to(parameter.device)) ** 2
            )
    return task_loss + (mu / 2.0) * penalty


def save_checkpoint(path: str | Path, state: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    torch.save(state, temporary)
    os.replace(temporary, target)


def run_federated(
    model: nn.Module,
    client_data: list[tuple[np.ndarray, np.ndarray]],
    X_validation: np.ndarray,
    y_validation: np.ndarray,
    config: dict[str, Any],
    device: torch.device,
    algorithm: str,
    seed: int,
    checkpoint_path: str | Path | None = None,
    resume: bool = True,
    checkpoint_mirror_path: str | Path | None = None,
) -> tuple[nn.Module, list[dict[str, Any]], dict[str, Any]]:
    if algorithm not in {"fedavg", "fedprox"}:
        raise ValueError("algorithm must be fedavg or fedprox.")
    if not client_data or any(len(y) == 0 for _, y in client_data):
        raise ValueError("Every federated client must have training data.")
    rounds = int(config["federated"]["rounds"])
    fraction = float(config["federated"].get("client_fraction", 1.0))
    if not 0 < fraction <= 1:
        raise ValueError("client_fraction must be in (0, 1].")
    selected_per_round = max(1, int(np.ceil(len(client_data) * fraction)))
    mu = float(config["federated"]["proximal_mu"]) if algorithm == "fedprox" else 0.0
    class_weights = (
        class_weights_from_labels(np.concatenate([y for _, y in client_data]), device)
        if config["training"].get("class_weighting", True) else None
    )
    model.to(device)
    history: list[dict[str, Any]] = []
    start_round = 1
    path = Path(checkpoint_path) if checkpoint_path else None
    if resume and path and path.is_file():
        state = torch.load(path, map_location="cpu", weights_only=True)
        if state.get("algorithm") != algorithm or int(state.get("seed", -1)) != seed:
            raise ValueError("Checkpoint algorithm/seed does not match the requested run.")
        if state.get("config") != config:
            raise ValueError("Checkpoint configuration differs; refusing an unsafe resume.")
        model.load_state_dict(state["model"])
        history = list(state["history"])
        start_round = int(state["completed_round"]) + 1

    state_size = serialized_state_size_bytes(model)
    round_times: list[float] = []
    for round_number in range(start_round, rounds + 1):
        round_started = time.perf_counter()
        rng = np.random.default_rng(seed + round_number)
        participants = sorted(
            rng.choice(len(client_data), size=selected_per_round, replace=False).tolist()
        )
        global_state = {
            name: tensor.detach().cpu().clone() for name, tensor in model.state_dict().items()
        }
        client_states = []
        sample_counts = []
        client_times = []
        processed = 0
        effective_batches = []
        retries = []
        for client_id in participants:
            X_client, y_client = client_data[client_id]
            local_model = copy.deepcopy(model)
            local_model.load_state_dict(global_state)
            reference = {
                name: tensor.detach().clone() for name, tensor in global_state.items()
            }
            trained, telemetry = train_model(
                local_model,
                X_client,
                y_client,
                config,
                device,
                epochs=int(config["federated"]["local_epochs"]),
                seed=seed + round_number * 10_000 + client_id,
                proximal_reference=reference if algorithm == "fedprox" else None,
                proximal_mu=mu,
                class_weights=class_weights,
            )
            client_states.append({
                name: tensor.detach().cpu().clone()
                for name, tensor in trained.state_dict().items()
            })
            sample_counts.append(len(y_client))
            client_times.append(telemetry["client_training_time_seconds"])
            processed += int(telemetry["processed_samples"])
            effective_batches.append(int(telemetry["effective_batch_size"]))
            retries.extend(telemetry["batch_size_retries"])
            del local_model, trained
        model.load_state_dict(fedavg(client_states, sample_counts))
        validation_started = time.perf_counter()
        validation_metrics, _, _ = evaluate_model(
            model,
            X_validation,
            y_validation,
            device,
            batch_size=int(config["training"]["batch_size"]),
            precision=config["training"].get("precision", "auto"),
        )
        evaluation_seconds = time.perf_counter() - validation_started
        round_seconds = time.perf_counter() - round_started
        round_times.append(round_seconds)
        # One full parameter download and upload per participating client.
        communication_bytes = state_size * 2 * len(participants)
        record = {
            "round": round_number,
            "algorithm": algorithm,
            **validation_metrics,
            "round_time_seconds": round_seconds,
            "client_training_time_seconds": float(sum(client_times)),
            "evaluation_time_seconds": evaluation_seconds,
            "processed_samples": processed,
            "effective_batch_size": min(effective_batches),
            "batch_size_retries": retries,
            "participants": participants,
            "communication_bytes": communication_bytes,
            "model_parameter_bytes": state_size,
            "precision": config["training"].get("precision", "auto"),
            "peak_gpu_memory_bytes": (
                int(torch.cuda.max_memory_allocated(device)) if device.type == "cuda" else None
            ),
        }
        history.append(record)
        print(
            f"{algorithm} round {round_number}/{rounds}: "
            f"val_macro_f1={record['macro_f1']:.4f}, "
            f"round={round_seconds:.2f}s"
        )
        if path and config.get("checkpointing", {}).get("enabled", True):
            save_checkpoint(path, {
                "model": model.state_dict(),
                "history": history,
                "completed_round": round_number,
                "algorithm": algorithm,
                "seed": seed,
                "config": config,
            })
            if checkpoint_mirror_path:
                mirror = Path(checkpoint_mirror_path)
                mirror.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, mirror)
            record["checkpoint_size_bytes"] = path.stat().st_size
    convergence_round = None
    patience = 5
    tolerance = 1e-4
    scores = [float(item["macro_f1"]) for item in history if item.get("macro_f1") is not None]
    # The first patience-sized window has no earlier scores to compare
    # against, so the check starts at the next window. Starting at
    # `patience` would call max() on the empty slice scores[:0] and
    # crash with "max() iterable argument is empty".
    for end in range(patience + 1, len(scores) + 1):
        earlier_best = max(scores[:end - patience])
        recent_best = max(scores[end - patience:end])
        if recent_best - earlier_best < tolerance:
            convergence_round = end - patience + 1
            break
    return model, history, {
        "communication_rounds": len(history),
        "model_parameter_count": sum(p.numel() for p in model.parameters()),
        "model_parameter_bytes": state_size,
        "upload_bytes": sum(item["communication_bytes"] // 2 for item in history),
        "download_bytes": sum(item["communication_bytes"] // 2 for item in history),
        "total_communication_bytes": sum(item["communication_bytes"] for item in history),
        "round_times_seconds": round_times,
        "resumed_from_round": start_round - 1 if start_round > 1 else None,
        "rounds_to_convergence": convergence_round,
    }
