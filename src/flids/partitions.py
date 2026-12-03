from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np


def partition_indices(
    labels: np.ndarray,
    num_clients: int,
    method: str = "iid",
    seed: int = 42,
    alpha: float = 0.5,
    source_datasets: np.ndarray | None = None,
) -> list[np.ndarray]:
    labels = np.asarray(labels, dtype=int)
    if num_clients < 2:
        raise ValueError("num_clients must be at least two.")
    if len(labels) < num_clients:
        raise ValueError("There must be at least one sample per client.")
    if method not in {"iid", "dirichlet", "dataset_based"}:
        raise ValueError("method must be iid, dirichlet, or dataset_based.")
    if method == "dirichlet" and alpha <= 0:
        raise ValueError("Dirichlet alpha must be positive.")
    rng = np.random.default_rng(seed)
    buckets: list[list[int]] = [[] for _ in range(num_clients)]
    if method == "dataset_based":
        if source_datasets is None or len(source_datasets) != len(labels):
            raise ValueError("dataset_based partitioning requires one source dataset per row.")
        unique_sources = sorted(np.unique(source_datasets).tolist())
        client_groups = [unique_sources[i % len(unique_sources)] for i in range(num_clients)]
        for source in unique_sources:
            assigned = [i for i, value in enumerate(client_groups) if value == source]
            rows = np.flatnonzero(source_datasets == source)
            rng.shuffle(rows)
            for position, row in enumerate(rows):
                buckets[assigned[position % len(assigned)]].append(int(row))
    else:
        for label in np.unique(labels):
            rows = np.flatnonzero(labels == label)
            rng.shuffle(rows)
            if method == "iid":
                distributions = np.array_split(rows, num_clients)
            else:
                proportions = rng.dirichlet(np.full(num_clients, alpha))
                counts = rng.multinomial(len(rows), proportions)
                boundaries = np.cumsum(counts)[:-1]
                distributions = np.split(rows, boundaries)
            for index, shard in enumerate(distributions):
                buckets[index].extend(shard.tolist())
    # Empty clients can occur for very small or highly skewed data. Rebalance
    # deterministically without duplicating or dropping any sample.
    for empty_index in [i for i, bucket in enumerate(buckets) if not bucket]:
        donor = max(range(num_clients), key=lambda i: len(buckets[i]))
        if len(buckets[donor]) <= 1:
            raise ValueError("Unable to create non-empty clients from this partition.")
        buckets[empty_index].append(buckets[donor].pop())
    partitions = [np.asarray(sorted(bucket), dtype=np.int64) for bucket in buckets]
    combined = np.concatenate(partitions)
    if len(combined) != len(labels) or not np.array_equal(np.sort(combined), np.arange(len(labels))):
        raise RuntimeError("Partitioning lost or duplicated training sample indices.")
    return partitions


def partition_metadata(
    indices: list[np.ndarray],
    labels: np.ndarray,
    method: str,
    seed: int,
    alpha: float,
    source_datasets: np.ndarray | None = None,
) -> list[dict[str, Any]]:
    result = []
    for client_id, rows in enumerate(indices):
        source_counts = Counter(
            source_datasets[rows].tolist()
        ) if source_datasets is not None else Counter()
        result.append({
            "client_id": f"client_{client_id}",
            "source_dataset_counts": dict(source_counts),
            "train_samples": int(len(rows)),
            "validation_samples": 0,
            "class_distribution": {
                str(label): int(np.sum(labels[rows] == label)) for label in (0, 1)
            },
            "partition_method": method,
            "dirichlet_alpha": alpha if method == "dirichlet" else None,
            "random_seed": int(seed),
        })
    return result
