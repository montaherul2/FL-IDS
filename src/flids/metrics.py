from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)


def binary_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_probability: np.ndarray | None = None,
) -> dict[str, float | None]:
    truth = np.asarray(y_true, dtype=int).reshape(-1)
    prediction = np.asarray(y_pred, dtype=int).reshape(-1)
    if truth.shape != prediction.shape or len(truth) == 0:
        raise ValueError("y_true and y_pred must have equal, non-zero lengths.")
    if not set(np.unique(truth)).issubset({0, 1}) or not set(np.unique(prediction)).issubset({0, 1}):
        raise ValueError("Binary labels must use 0=benign and 1=attack.")
    tn, fp, fn, tp = confusion_matrix(truth, prediction, labels=[0, 1]).ravel()
    probabilities = None
    if y_probability is not None:
        probabilities = np.asarray(y_probability, dtype=float).reshape(-1)
        if len(probabilities) != len(truth):
            raise ValueError("y_probability must have one value per sample.")
        if not np.all(np.isfinite(probabilities)):
            raise ValueError("y_probability contains non-finite values.")
    auc = (
        float(roc_auc_score(truth, probabilities))
        if probabilities is not None and len(np.unique(truth)) == 2 else None
    )
    average_precision = (
        float(average_precision_score(truth, probabilities))
        if probabilities is not None and np.any(truth == 1) else None
    )
    precision = float(precision_score(truth, prediction, pos_label=1, zero_division=0))
    recall = float(recall_score(truth, prediction, pos_label=1, zero_division=0))
    mcc_denominator = np.sqrt(
        float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    )
    mcc = float((tp * tn - fp * fn) / mcc_denominator) if mcc_denominator else 0.0
    return {
        "accuracy": float(accuracy_score(truth, prediction)),
        "precision": precision,
        "recall": recall,
        "macro_f1": float(f1_score(
            truth, prediction, labels=[0, 1], average="macro", zero_division=0
        )),
        "weighted_f1": float(f1_score(
            truth, prediction, labels=[0, 1], average="weighted", zero_division=0
        )),
        "attack_recall": recall,
        "attack_precision": precision,
        "attack_f1": float(f1_score(truth, prediction, pos_label=1, zero_division=0)),
        "benign_recall": float(recall_score(truth, prediction, pos_label=0, zero_division=0)),
        "fpr": float(fp / (fp + tn)) if (fp + tn) else None,
        "fnr": float(fn / (fn + tp)) if (fn + tp) else None,
        "specificity": float(tn / (tn + fp)) if (tn + fp) else None,
        "balanced_accuracy": (
            float(balanced_accuracy_score(truth, prediction))
            if len(np.unique(truth)) == 2 else None
        ),
        "mcc": mcc,
        "roc_auc": auc,
        "pr_auc": average_precision,
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def confusion_matrix_array(y_true: np.ndarray, y_pred: np.ndarray) -> np.ndarray:
    return confusion_matrix(y_true, y_pred, labels=[0, 1])


def metric_summary(rows: list[dict[str, Any]], key: str) -> dict[str, float | None]:
    values = np.asarray(
        [row[key] for row in rows if row.get(key) is not None], dtype=float
    )
    if not len(values):
        return {"mean": None, "std": None, "worst": None}
    return {
        "mean": float(values.mean()),
        "std": float(values.std(ddof=1)) if len(values) > 1 else 0.0,
        "worst": float(values.min()),
    }
