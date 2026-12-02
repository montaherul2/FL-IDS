"""Feature selection and ranking utilities shared across datasets."""

from collections.abc import Mapping

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif


def correlation_filter(
    data: pd.DataFrame,
    threshold: float = 0.95,
) -> pd.DataFrame:
    """Return numeric columns after removing highly correlated duplicates."""
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0 and 1")
    numeric = data.select_dtypes(include=[np.number])
    if numeric.empty:
        return numeric.copy()
    correlation = numeric.corr().abs()
    upper = correlation.where(
        np.triu(np.ones(correlation.shape, dtype=bool), k=1),
        other=False,
    )
    dropped = [
        column
        for column in upper.columns
        if (upper[column] > threshold).any()
    ]
    return numeric.drop(columns=dropped)


def _feature_matrix(
    X: pd.DataFrame | np.ndarray,
) -> tuple[np.ndarray, list[str]]:
    if isinstance(X, pd.DataFrame):
        names = [str(column) for column in X.columns]
        values = X.to_numpy()
    else:
        values = np.asarray(X)
        if values.ndim != 2:
            raise ValueError("X must be a two-dimensional feature matrix")
        names = [f"feature_{index}" for index in range(values.shape[1])]
    if values.ndim != 2:
        raise ValueError("X must be a two-dimensional feature matrix")
    return values, names


def mutual_information_ranking(
    X: pd.DataFrame | np.ndarray,
    y: pd.Series | np.ndarray,
    random_state: int = 42,
) -> pd.Series:
    """Rank features by mutual information with the target."""
    values, names = _feature_matrix(X)
    scores = mutual_info_classif(values, np.asarray(y), random_state=random_state)
    return pd.Series(scores, index=names, name="mutual_information").sort_values(
        ascending=False,
        kind="mergesort",
    )


def rf_importance(
    X: pd.DataFrame | np.ndarray,
    y: pd.Series | np.ndarray,
    random_state: int = 42,
    n_estimators: int = 300,
) -> pd.Series:
    """Rank features by a balanced random forest's impurity importance."""
    if n_estimators < 1:
        raise ValueError("n_estimators must be a positive integer")
    values, names = _feature_matrix(X)
    model = RandomForestClassifier(
        n_estimators=n_estimators,
        class_weight="balanced",
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(values, np.asarray(y))
    return pd.Series(
        model.feature_importances_,
        index=names,
        name="rf_importance",
    ).sort_values(ascending=False, kind="mergesort")


def aggregate_ranks(rankings: Mapping[str, pd.Series]) -> pd.DataFrame:
    """Aggregate per-dataset feature score series using mean ordinal rank."""
    if not rankings:
        raise ValueError("At least one dataset ranking is required")
    rank_columns = {}
    for dataset_name, scores in rankings.items():
        if not isinstance(scores, pd.Series):
            scores = pd.Series(scores)
        ordered_features = scores.dropna().sort_values(
            ascending=False,
            kind="mergesort",
        )
        rank_columns[str(dataset_name)] = pd.Series(
            np.arange(1, len(ordered_features) + 1, dtype=float),
            index=ordered_features.index,
            name=str(dataset_name),
        )
    result = pd.DataFrame(rank_columns)
    result["mean_rank"] = result.mean(axis=1, skipna=True)
    result["datasets_ranked"] = result[list(rank_columns)].count(axis=1)
    return result.sort_values(
        ["mean_rank", "datasets_ranked"],
        ascending=[True, False],
        kind="mergesort",
    )
