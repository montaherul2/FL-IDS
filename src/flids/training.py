from __future__ import annotations

import copy
import gc
import os
import shutil
import time
from pathlib import Path
from typing import Any

import numpy as np
import psutil
import torch
from sklearn.utils.class_weight import compute_class_weight
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from flids.metrics import binary_metrics
from flids.reproducibility import seed_everything
from flids.runtime import preferred_precision


def make_loader(
    X: np.ndarray,
    y: np.ndarray,
    batch_size: int,
    shuffle: bool,
    device: torch.device,
    num_workers: int = 0,
) -> DataLoader:
    dataset = TensorDataset(
        torch.as_tensor(np.asarray(X), dtype=torch.float32),
        torch.as_tensor(np.asarray(y), dtype=torch.long),
    )
    return DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=max(0, min(num_workers, 2)),
        pin_memory=bool(device.type == "cuda"),
        persistent_workers=bool(num_workers > 0),
    )


def class_weights_from_labels(labels: np.ndarray, device: torch.device) -> torch.Tensor | None:
    unique = np.unique(labels)
    if len(unique) < 2:
        return None
    weights = compute_class_weight("balanced", classes=np.array([0, 1]), y=labels)
    return torch.as_tensor(weights, dtype=torch.float32, device=device)


def evaluate_model(
    model: nn.Module,
    X: np.ndarray,
    y: np.ndarray,
    device: torch.device,
    batch_size: int = 512,
    precision: str = "fp32",
) -> tuple[dict[str, Any], np.ndarray, np.ndarray]:
    loader = make_loader(X, y, batch_size, False, device)
    model.eval()
    predictions: list[np.ndarray] = []
    probabilities: list[np.ndarray] = []
    labels: list[np.ndarray] = []
    amp_enabled = device.type == "cuda" and precision in {"fp16", "bf16"}
    amp_dtype = torch.float16 if precision == "fp16" else torch.bfloat16
    with torch.inference_mode():
        for features, target in loader:
            features = features.to(device, non_blocking=device.type == "cuda")
            target = target.to(device, non_blocking=device.type == "cuda")
            with torch.autocast(
                device_type=device.type, dtype=amp_dtype, enabled=amp_enabled
            ):
                logits = model(features)
            prob = torch.softmax(logits.float(), dim=1)[:, 1]
            predictions.append(logits.argmax(dim=1).cpu().numpy())
            probabilities.append(prob.cpu().numpy())
            labels.append(target.cpu().numpy())
    y_true = np.concatenate(labels)
    y_pred = np.concatenate(predictions)
    y_prob = np.concatenate(probabilities)
    return binary_metrics(y_true, y_pred, y_prob), y_pred, y_prob


def _train_once(
    initial_state: dict[str, torch.Tensor],
    model: nn.Module,
    X: np.ndarray,
    y: np.ndarray,
    config: dict[str, Any],
    device: torch.device,
    epochs: int,
    seed: int,
    proximal_reference: dict[str, torch.Tensor] | None = None,
    proximal_mu: float = 0.0,
    batch_size: int | None = None,
    class_weights: torch.Tensor | None = None,
    checkpoint_path: str | Path | None = None,
    resume: bool = False,
    checkpoint_mirror_path: str | Path | None = None,
) -> tuple[nn.Module, dict[str, Any]]:
    seed_everything(seed, deterministic=True)
    model.load_state_dict(initial_state)
    model.to(device)
    active_batch = batch_size or int(config["training"]["batch_size"])
    loader = make_loader(
        X, y, active_batch, True, device,
        num_workers=int(config["environment"].get("num_workers", 0)),
    )
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=float(config["training"]["learning_rate"]),
        weight_decay=float(config["training"].get("weight_decay", 0.0)),
    )
    criterion = nn.CrossEntropyLoss(
        weight=class_weights.to(device) if class_weights is not None else None
    )
    start_epoch = 0
    checkpoint = Path(checkpoint_path) if checkpoint_path else None
    if resume and checkpoint and checkpoint.is_file():
        saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
        if (
            int(saved.get("seed", -1)) != seed
            or int(saved.get("requested_epochs", -1)) != epochs
            or saved.get("training_config") != config["training"]
        ):
            raise ValueError("Training checkpoint settings do not match this run.")
        model.load_state_dict(saved["model"])
        optimizer.load_state_dict(saved["optimizer"])
        start_epoch = int(saved["completed_epochs"])
    precision = preferred_precision(device, config["training"].get("precision", "auto"))
    amp_enabled = device.type == "cuda" and precision in {"fp16", "bf16"}
    amp_dtype = torch.float16 if precision == "fp16" else torch.bfloat16
    scaler = torch.amp.GradScaler("cuda", enabled=amp_enabled and precision == "fp16")
    reference = {
        name: tensor.detach().to(device)
        for name, tensor in (proximal_reference or {}).items()
    }
    started = time.perf_counter()
    processed = 0
    model.train()
    for epoch in range(start_epoch, epochs):
        for features, target in loader:
            features = features.to(device, non_blocking=device.type == "cuda")
            target = target.to(device, non_blocking=device.type == "cuda")
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(
                device_type=device.type, dtype=amp_dtype, enabled=amp_enabled
            ):
                logits = model(features)
                loss = criterion(logits, target)
            if proximal_mu:
                penalty = loss.new_zeros(())
                for name, parameter in model.named_parameters():
                    if name in reference:
                        penalty = penalty + torch.sum((parameter - reference[name]) ** 2)
                loss = loss + (proximal_mu / 2.0) * penalty
            if scaler.is_enabled():
                scaler.scale(loss).backward()
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(
                    model.parameters(),
                    float(config["training"].get("gradient_clip_norm", 5.0)),
                )
                scaler.step(optimizer)
                scaler.update()
            else:
                loss.backward()
                torch.nn.utils.clip_grad_norm_(
                    model.parameters(),
                    float(config["training"].get("gradient_clip_norm", 5.0)),
                )
                optimizer.step()
            processed += len(target)
        if checkpoint:
            checkpoint.parent.mkdir(parents=True, exist_ok=True)
            temporary = checkpoint.with_suffix(checkpoint.suffix + ".tmp")
            torch.save({
                "model": model.state_dict(),
                "optimizer": optimizer.state_dict(),
                "completed_epochs": epoch + 1,
                "requested_epochs": epochs,
                "seed": seed,
                "training_config": config["training"],
                "effective_batch_size": active_batch,
            }, temporary)
            os.replace(temporary, checkpoint)
            if checkpoint_mirror_path:
                mirror = Path(checkpoint_mirror_path)
                mirror.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(checkpoint, mirror)
    elapsed = time.perf_counter() - started
    telemetry = {
        "training_time_seconds": elapsed,
        "client_training_time_seconds": elapsed,
        "processed_samples": processed,
        "effective_batch_size": active_batch,
        "precision": precision,
        "peak_gpu_memory_bytes": (
            int(torch.cuda.max_memory_allocated(device)) if device.type == "cuda" else None
        ),
        "ram_used_bytes": int(psutil.virtual_memory().used),
        "resumed_completed_epochs": start_epoch,
    }
    return model, telemetry


def train_model(
    model: nn.Module,
    X: np.ndarray,
    y: np.ndarray,
    config: dict[str, Any],
    device: torch.device,
    epochs: int,
    seed: int,
    proximal_reference: dict[str, torch.Tensor] | None = None,
    proximal_mu: float = 0.0,
    class_weights: torch.Tensor | None = None,
    checkpoint_path: str | Path | None = None,
    resume: bool = False,
    checkpoint_mirror_path: str | Path | None = None,
) -> tuple[nn.Module, dict[str, Any]]:
    model_template = copy.deepcopy(model).cpu()
    initial_state = {
        name: tensor.detach().cpu().clone() for name, tensor in model.state_dict().items()
    }
    configured_sizes = config["environment"].get(
        "oom_batch_sizes", [int(config["training"]["batch_size"])]
    )
    starting_batch = int(config["training"]["batch_size"])
    candidates = [starting_batch] + [
        int(value) for value in configured_sizes if int(value) < starting_batch
    ]
    candidates = list(dict.fromkeys(value for value in candidates if value > 0))
    attempts: list[dict[str, Any]] = []
    for batch_size in candidates:
        try:
            if device.type == "cuda":
                torch.cuda.reset_peak_memory_stats(device)
            precision_config = (
                config["training"].get("precision", "auto")
                if config["environment"].get("mixed_precision", True)
                else "fp32"
            )
            train_config = copy.deepcopy(config)
            train_config["training"]["precision"] = precision_config
            trained, telemetry = _train_once(
                initial_state, model, X, y, train_config, device, epochs, seed,
                proximal_reference, proximal_mu, batch_size, class_weights,
                checkpoint_path, resume or bool(attempts), checkpoint_mirror_path,
            )
            telemetry["batch_size_retries"] = attempts
            return trained, telemetry
        except torch.cuda.OutOfMemoryError as error:
            attempts.append({"batch_size": batch_size, "error": str(error)})
            del model
            gc.collect()
            torch.cuda.empty_cache()
            model = copy.deepcopy(model_template)
            if not candidates or batch_size == candidates[-1]:
                raise RuntimeError(
                    f"CUDA out of memory after retries {attempts}; no experiment was skipped."
                ) from error
    raise RuntimeError(f"Unable to train model with batch sizes {candidates}.")
