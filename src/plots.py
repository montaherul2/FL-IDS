"""Plotting helpers for federated-learning evaluation."""

from collections.abc import Sequence
from os import PathLike

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from matplotlib.axes import Axes
from matplotlib.figure import Figure


SavePath = str | PathLike[str] | None


def plot_convergence(
    rounds: Sequence,
    fedavg_macro_f1: Sequence,
    fedprox_macro_f1: Sequence,
    save_path: SavePath = None,
) -> tuple[Figure, Axes]:
    """Plot macro-F1 by federated round for FedAvg and FedProx."""
    fig, ax = plt.subplots()
    ax.plot(rounds, fedavg_macro_f1, marker="o", label="FedAvg")
    ax.plot(rounds, fedprox_macro_f1, marker="s", label="FedProx")
    ax.set(
        xlabel="Federated round",
        ylabel="Macro-F1",
        title="Convergence by Federated Round",
    )
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    if save_path is not None:
        fig.savefig(save_path, bbox_inches="tight")
    return fig, ax


def plot_cross_dataset_heatmap(
    train_datasets: Sequence[str],
    test_datasets: Sequence[str],
    macro_f1_scores: Sequence[Sequence[float]],
    save_path: SavePath = None,
) -> tuple[Figure, Axes]:
    """Plot macro-F1 scores with training datasets as rows and test sets as columns."""
    scores = np.asarray(macro_f1_scores, dtype=float)
    expected_shape = (len(train_datasets), len(test_datasets))
    if scores.shape != expected_shape:
        raise ValueError(
            "macro_f1_scores shape must match the number of train and test datasets"
        )

    fig, ax = plt.subplots()
    sns.heatmap(
        scores,
        annot=True,
        fmt=".3f",
        cmap="viridis",
        vmin=0,
        vmax=1,
        xticklabels=test_datasets,
        yticklabels=train_datasets,
        ax=ax,
    )
    ax.set(xlabel="Test dataset", ylabel="Train dataset", title="Cross-Dataset Macro-F1")
    fig.tight_layout()
    if save_path is not None:
        fig.savefig(save_path, bbox_inches="tight")
    return fig, ax


def plot_method_comparison(
    methods: Sequence[str],
    macro_f1_scores: Sequence[float],
    fpr_scores: Sequence[float],
    save_path: SavePath = None,
) -> tuple[Figure, Axes]:
    """Plot macro-F1 and false-positive rate for each method."""
    if not (len(methods) == len(macro_f1_scores) == len(fpr_scores)):
        raise ValueError("methods, macro_f1_scores, and fpr_scores must have equal lengths")

    positions = np.arange(len(methods))
    width = 0.38
    fig, ax = plt.subplots()
    ax.bar(positions - width / 2, macro_f1_scores, width, label="Macro-F1")
    ax.bar(positions + width / 2, fpr_scores, width, label="FPR")
    ax.set_xticks(positions, methods)
    ax.set(ylabel="Score", title="Method Comparison")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    if save_path is not None:
        fig.savefig(save_path, bbox_inches="tight")
    return fig, ax
