"""Evaluation metrics for binary classification."""

from collections.abc import Sequence

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def macro_f1(y_true: Sequence, y_pred: Sequence) -> float:
    """Return macro-averaged F1, assigning zero to classes with no predictions."""
    return float(f1_score(y_true, y_pred, average="macro", zero_division=0))


def binary_metrics(
    y_true: Sequence,
    y_pred: Sequence,
    y_prob: Sequence,
) -> dict[str, float]:
    """Return standard binary classification metrics.

    Labels are interpreted as 0 (negative) and 1 (positive). ``y_prob`` may be
    the positive-class probabilities or a two-column array of class probabilities.
    """
    probabilities = np.asarray(y_prob)
    if probabilities.ndim == 2:
        if probabilities.shape[1] != 2:
            raise ValueError("y_prob must have one column per binary class")
        probabilities = probabilities[:, 1]
    elif probabilities.ndim != 1:
        raise ValueError("y_prob must be a one-dimensional array or two-column array")

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "macro_f1": macro_f1(y_true, y_pred),
        "fpr": float(fp / (fp + tn)) if fp + tn else 0.0,
        "fnr": float(fn / (fn + tp)) if fn + tp else 0.0,
        "auroc": float(roc_auc_score(y_true, probabilities)),
    }
