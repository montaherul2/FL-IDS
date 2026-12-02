"""PyTorch utilities for FedAvg and FedProx simulations."""

from __future__ import annotations

import copy
import logging
import random
from collections import OrderedDict
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import torch
from sklearn.metrics import f1_score
from torch import nn
from torch.utils.data import DataLoader, Dataset


LOGGER = logging.getLogger(__name__)
SUPPORTED_SEEDS = (42, 123, 2026)
SUPPORTED_FEDPROX_MU = (0.01, 0.1)


def set_seed(seed: int) -> None:
    """Seed Python, NumPy, and PyTorch random number generators."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _as_loader(
    data: Dataset | DataLoader,
    batch_size: int,
    shuffle: bool,
) -> DataLoader:
    if isinstance(data, DataLoader):
        return data
    return DataLoader(data, batch_size=batch_size, shuffle=shuffle)


def _sample_count(data: Dataset | DataLoader) -> int:
    return len(data.dataset) if isinstance(data, DataLoader) else len(data)


def _unpack_batch(batch: Any, device: torch.device) -> tuple[torch.Tensor, torch.Tensor]:
    if not isinstance(batch, (tuple, list)) or len(batch) < 2:
        raise ValueError("Each dataset batch must contain features and labels.")
    features, labels = batch[0], batch[1]
    if not isinstance(features, torch.Tensor):
        features = torch.as_tensor(features)
    if not isinstance(labels, torch.Tensor):
        labels = torch.as_tensor(labels)
    return features.to(device=device, dtype=torch.float32), labels.to(
        device=device, dtype=torch.long
    ).view(-1)


def local_train(
    model: nn.Module,
    client_dataset: Dataset | DataLoader,
    global_state_dict: Mapping[str, torch.Tensor] | None = None,
    local_epochs: int = 1,
    mu: float = 0.0,
    batch_size: int = 256,
    learning_rate: float = 0.001,
    device: str | torch.device | None = None,
) -> OrderedDict[str, torch.Tensor]:
    """Train on one client and return its updated model state.

    When ``mu`` is positive, the FedProx penalty is applied relative to
    ``global_state_dict``. If omitted, the initial model weights are used.
    """
    if local_epochs < 1:
        raise ValueError("local_epochs must be at least 1.")
    if mu < 0:
        raise ValueError("mu must be non-negative.")
    if batch_size < 1 or learning_rate <= 0:
        raise ValueError("batch_size and learning_rate must be positive.")

    target_device = torch.device(
        device if device is not None else next(model.parameters()).device
    )
    model.to(target_device)
    model.train()
    initial_state = model.state_dict()
    reference = global_state_dict if global_state_dict is not None else initial_state
    reference_params = {
        name: reference[name].detach().clone().to(target_device)
        for name, _ in model.named_parameters()
        if name in reference
    }

    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    criterion = nn.CrossEntropyLoss()
    loader = _as_loader(client_dataset, batch_size=batch_size, shuffle=True)

    for _ in range(local_epochs):
        for batch in loader:
            features, labels = _unpack_batch(batch, target_device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(features)
            loss = criterion(logits, labels)
            if mu:
                proximal_term = loss.new_zeros(())
                for name, parameter in model.named_parameters():
                    if name in reference_params:
                        proximal_term = proximal_term + torch.sum(
                            (parameter - reference_params[name]) ** 2
                        )
                loss = loss + mu * proximal_term
            loss.backward()
            optimizer.step()

    return OrderedDict(
        (name, tensor.detach().clone())
        for name, tensor in model.state_dict().items()
    )


def fedavg(
    client_state_dicts: Sequence[Mapping[str, torch.Tensor]],
    client_sample_counts: Sequence[int],
) -> OrderedDict[str, torch.Tensor]:
    """Aggregate client states using their sample counts as weights."""
    if not client_state_dicts:
        raise ValueError("At least one client state dict is required.")
    if len(client_state_dicts) != len(client_sample_counts):
        raise ValueError("Each client state dict must have a sample count.")
    if any(count <= 0 for count in client_sample_counts):
        raise ValueError("Client sample counts must be positive.")

    keys = tuple(client_state_dicts[0].keys())
    if any(tuple(state.keys()) != keys for state in client_state_dicts[1:]):
        raise ValueError("All client state dicts must have identical keys.")
    total_samples = sum(client_sample_counts)
    aggregated: OrderedDict[str, torch.Tensor] = OrderedDict()

    for key in keys:
        tensors = [state[key] for state in client_state_dicts]
        if any(tensor.shape != tensors[0].shape for tensor in tensors[1:]):
            raise ValueError(f"Client tensors for {key!r} have different shapes.")
        if tensors[0].is_floating_point() or tensors[0].is_complex():
            result = torch.zeros_like(tensors[0])
            for tensor, count in zip(tensors, client_sample_counts):
                result.add_(tensor.to(result.device), alpha=count / total_samples)
            aggregated[key] = result
        else:
            aggregated[key] = tensors[0].detach().clone()
    return aggregated


def _evaluate_macro_f1(
    model: nn.Module,
    validation_dataset: Dataset | DataLoader,
    batch_size: int,
    device: torch.device,
) -> float:
    loader = _as_loader(validation_dataset, batch_size=batch_size, shuffle=False)
    model.eval()
    predictions: list[int] = []
    labels_all: list[int] = []
    with torch.no_grad():
        for batch in loader:
            features, labels = _unpack_batch(batch, device)
            predictions.extend(model(features).argmax(dim=1).cpu().tolist())
            labels_all.extend(labels.cpu().tolist())
    if not labels_all:
        raise ValueError("The validation dataset is empty.")
    return float(f1_score(labels_all, predictions, average="macro", zero_division=0))


def run_fed(
    model: nn.Module,
    client_datasets: Sequence[Dataset | DataLoader],
    validation_dataset: Dataset | DataLoader,
    algorithm: str = "fedavg",
    local_epochs: int = 1,
    mu: float = 0.01,
    rounds: int = 30,
    batch_size: int = 256,
    learning_rate: float = 0.001,
    seed: int = 42,
    device: str | torch.device | None = None,
) -> tuple[nn.Module, list[dict[str, int | float | str]]]:
    """Run federated training and return the final model and round history.

    Call once per configured local-epoch count (1 or 3) and algorithm. For
    FedProx, ``mu`` may be 0.01 or 0.1; FedAvg does not use it.
    """
    algorithm = algorithm.lower()
    if algorithm not in {"fedavg", "fedprox"}:
        raise ValueError("algorithm must be 'fedavg' or 'fedprox'.")
    if algorithm == "fedprox" and mu not in SUPPORTED_FEDPROX_MU:
        raise ValueError(
            f"FedProx mu must be one of {SUPPORTED_FEDPROX_MU}."
        )
    if not client_datasets:
        raise ValueError("At least one client dataset is required.")
    if rounds < 1:
        raise ValueError("rounds must be at least 1.")
    if local_epochs not in (1, 3):
        raise ValueError("local_epochs must be 1 or 3.")
    if any(_sample_count(dataset) <= 0 for dataset in client_datasets):
        raise ValueError("Client datasets must not be empty.")

    set_seed(seed)
    target_device = torch.device(
        device if device is not None else ("cuda" if torch.cuda.is_available() else "cpu")
    )
    global_model = copy.deepcopy(model).to(target_device)
    global_state = global_model.state_dict()
    sample_counts = [_sample_count(dataset) for dataset in client_datasets]
    history: list[dict[str, int | float | str]] = []

    for round_number in range(1, rounds + 1):
        client_states = []
        for client_dataset in client_datasets:
            client_model = copy.deepcopy(global_model)
            client_model.load_state_dict(global_state)
            client_states.append(
                local_train(
                    client_model,
                    client_dataset,
                    global_state_dict=global_state,
                    local_epochs=local_epochs,
                    mu=mu if algorithm == "fedprox" else 0.0,
                    batch_size=batch_size,
                    learning_rate=learning_rate,
                    device=target_device,
                )
            )

        global_state = fedavg(client_states, sample_counts)
        global_model.load_state_dict(global_state)
        macro_f1 = _evaluate_macro_f1(
            global_model, validation_dataset, batch_size, target_device
        )
        metrics: dict[str, int | float | str] = {
            "round": round_number,
            "algorithm": algorithm,
            "local_epochs": local_epochs,
            "mu": mu if algorithm == "fedprox" else 0.0,
            "macro_f1": macro_f1,
        }
        history.append(metrics)
        LOGGER.info(
            "round=%d algorithm=%s local_epochs=%d mu=%g macro_f1=%.6f",
            round_number,
            algorithm,
            local_epochs,
            metrics["mu"],
            macro_f1,
        )

    return global_model, history
