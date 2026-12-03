from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from flids.data import DatasetError, canonicalize_frame, discover_files, load_dataset_frame


@dataclass
class PreparedDataset:
    name: str
    X_train: np.ndarray
    y_train: np.ndarray
    X_validation: np.ndarray
    y_validation: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    feature_names: list[str]
    preprocessor: Any
    report: dict[str, Any]
    source_datasets_train: np.ndarray
    source_datasets_validation: np.ndarray
    source_datasets_test: np.ndarray
    cross_dataset_tests: dict[str, tuple[np.ndarray, np.ndarray]]


def _split_indices(
    labels: np.ndarray,
    test_size: float,
    validation_size: float,
    seed: int,
    groups: np.ndarray | None = None,
    prefer_group_split: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, str]:
    indices = np.arange(len(labels))
    if prefer_group_split and groups is not None and len(np.unique(groups)) >= 3:
        try:
            train_val, test = next(GroupShuffleSplit(
                n_splits=1, test_size=test_size, random_state=seed
            ).split(indices, labels, groups))
            relative_validation = validation_size / (1.0 - test_size)
            train_part, val_part = next(GroupShuffleSplit(
                n_splits=1,
                test_size=relative_validation,
                random_state=seed + 1,
            ).split(train_val, labels[train_val], groups[train_val]))
            train, validation = train_val[train_part], train_val[val_part]
            if all(set(np.unique(labels[part])) == {0, 1} for part in (train, validation, test)):
                return train, validation, test, "source-file-group"
        except (ValueError, StopIteration):
            pass
    if min(np.bincount(labels.astype(int), minlength=2)) < 3:
        raise DatasetError(
            "At least three examples of both benign and attack labels are required "
            "for stratified train/validation/test splits."
        )
    train_val, test = train_test_split(
        indices, test_size=test_size, random_state=seed, stratify=labels
    )
    relative_validation = validation_size / (1.0 - test_size)
    train, validation = train_test_split(
        train_val,
        test_size=relative_validation,
        random_state=seed + 1,
        stratify=labels[train_val],
    )
    return train, validation, test, "stratified-random-row"


def _build_transformer(X_train: pd.DataFrame) -> tuple[Pipeline, list[str], list[str]]:
    numeric = [column for column in X_train if pd.api.types.is_numeric_dtype(X_train[column])]
    categorical = [column for column in X_train if column not in numeric]
    transformers = []
    if numeric:
        transformers.append((
            "numeric",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
                ("scaler", StandardScaler()),
            ]),
            numeric,
        ))
    if categorical:
        transformers.append((
            "categorical",
            Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
                ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ]),
            categorical,
        ))
    pipeline = Pipeline([(
        "transform",
        ColumnTransformer(transformers, remainder="drop", verbose_feature_names_out=False),
    )])
    return pipeline, numeric, categorical


def _detect_frozen_splits(path: str | Path) -> dict[str, Path] | None:
    """Return pre-split train/validation/test files if the directory holds them.

    The repository ships frozen, stratified 70/10/20 splits per dataset
    (datasets/<name>/processed/train|validation|test.parquet). Those files
    are the held-out test definition: concatenating them and re-splitting
    would mix test rows back into training. A complete frozen set is used
    verbatim; a partial set falls through to the normal re-split path.
    """
    try:
        files = discover_files(path)
    except (FileNotFoundError, DatasetError):
        return None
    by_stem = {file.stem.lower(): file for file in files}
    if {"train", "validation", "test"} <= set(by_stem):
        return {
            "train": by_stem["train"],
            "validation": by_stem["validation"],
            "test": by_stem["test"],
        }
    if {"train", "val", "test"} <= set(by_stem):
        return {
            "train": by_stem["train"],
            "validation": by_stem["val"],
            "test": by_stem["test"],
        }
    return None


def _load_frozen_splits(
    dataset: str,
    frozen: dict[str, Path],
    config: dict[str, Any],
    label_candidates: list[str] | None,
    numeric_label_map: dict[str, int] | None,
    label_rules: dict[str, list[str]] | None,
    feature_mode: str = "canonical",
) -> dict[str, Any]:
    """Load a frozen train/validation/test set without re-splitting it."""
    frames: dict[str, dict[str, Any]] = {}
    input_reports: list[dict[str, Any]] = []
    total_unknown = 0
    total_duplicates = 0
    label_mapping: dict[str, Any] | None = None
    for split in ("train", "validation", "test"):
        frame, input_report = load_dataset_frame(frozen[split])
        input_reports.append(input_report)
        features, target, mapping_report = canonicalize_frame(
            frame.drop(columns=["_source_file"], errors="ignore"),
            dataset,
            label_candidates=label_candidates,
            numeric_label_map=numeric_label_map,
            label_rules=label_rules,
            feature_mode=feature_mode,
        )
        if label_mapping is None:
            label_mapping = mapping_report
        unknown_rows = target.isna().to_numpy()
        unknown_count = int(unknown_rows.sum())
        policy = config["classification"]["unknown_label_policy"]
        if unknown_count and policy == "error":
            raise DatasetError(
                f"{dataset} has {unknown_count} unknown labels in its {split} "
                f"split; review mappings before training: "
                f"{mapping_report['label_report']['unknown_label_counts']}"
            )
        total_unknown += unknown_count
        keep = ~unknown_rows
        features = features.loc[keep].reset_index(drop=True)
        labels = target.loc[keep].astype(int).to_numpy()
        features = features.replace([np.inf, -np.inf], np.nan)
        before_duplicates = len(features)
        if config["data"].get("remove_duplicates", True):
            duplicated = features.assign(_target=labels).duplicated()
            keep = ~duplicated.to_numpy()
            features = features.loc[keep].reset_index(drop=True)
            labels = labels[keep]
        total_duplicates += before_duplicates - len(features)
        frames[split] = {
            "frame": features,
            "labels": labels,
        }
    split_sizes = {split: len(frames[split]["frame"]) for split in ("train", "validation", "test")}
    return {
        "name": dataset,
        "train": frames["train"]["frame"],
        "validation": frames["validation"]["frame"],
        "test": frames["test"]["frame"],
        "y_train": frames["train"]["labels"],
        "y_validation": frames["validation"]["labels"],
        "y_test": frames["test"]["labels"],
        "source_train": np.full(split_sizes["train"], dataset, dtype=object),
        "source_validation": np.full(split_sizes["validation"], dataset, dtype=object),
        "source_test": np.full(split_sizes["test"], dataset, dtype=object),
        "report": {
            "dataset": dataset,
            "source": {
                "files": [str(f) for r in input_reports for f in r["files"]],
                "input_rows": sum(r["input_rows"] for r in input_reports),
                "loaded_rows": sum(r["loaded_rows"] for r in input_reports),
                "explicit_sample_rows": None,
                "sampling_applied": False,
                "fingerprint": [fp for r in input_reports for fp in r["fingerprint"]],
            },
            "label_mapping": label_mapping,
            "unknown_rows_dropped": total_unknown,
            "duplicate_rows_removed": total_duplicates,
            "split_method": "frozen-repo-split",
            "frozen_split_files": {split: str(frozen[split].name) for split in ("train", "validation", "test")},
            "split_sizes": split_sizes,
            "split_class_counts": {
                split: {str(label): int(np.sum(frames[split]["labels"] == label)) for label in (0, 1)}
                for split in ("train", "validation", "test")
            },
        },
    }


def _load_and_split(
    dataset: str,
    path: str | Path,
    config: dict[str, Any],
    seed: int,
    label_candidates: list[str] | None,
    numeric_label_map: dict[str, int] | None,
    label_rules: dict[str, list[str]] | None,
    label_from_parent_directory: bool,
    feature_mode: str = "canonical",
) -> dict[str, Any]:
    frozen = _detect_frozen_splits(path)
    if frozen is not None:
        return _load_frozen_splits(
            dataset, frozen, config, label_candidates, numeric_label_map, label_rules,
            feature_mode,
        )
    frame, input_report = load_dataset_frame(
        path,
        int(config["data"]["chunk_size"]),
        sample_rows=(
            config["data"].get("explicit_sample_rows")
            or config["data"].get("max_rows_per_dataset")
        ),
        random_state=seed,
        label_from_parent_directory=label_from_parent_directory,
    )
    source_files = frame["_source_file"].astype(str).to_numpy()
    features, target, mapping_report = canonicalize_frame(
        frame.drop(columns=["_source_file"], errors="ignore"),
        dataset,
        label_candidates=label_candidates,
        numeric_label_map=numeric_label_map,
        label_rules=label_rules,
        label_from_parent_directory=label_from_parent_directory,
        feature_mode=feature_mode,
    )
    unknown_rows = target.isna().to_numpy()
    unknown_count = int(unknown_rows.sum())
    policy = config["classification"]["unknown_label_policy"]
    if unknown_count and policy == "error":
        raise DatasetError(
            f"{dataset} has {unknown_count} unknown labels; review mappings before training: "
            f"{mapping_report['label_report']['unknown_label_counts']}"
        )
    keep = ~unknown_rows
    features = features.loc[keep].reset_index(drop=True)
    labels = target.loc[keep].astype(int).to_numpy()
    source_files = source_files[keep]
    features = features.replace([np.inf, -np.inf], np.nan)

    before_duplicates = len(features)
    if config["data"].get("remove_duplicates", True):
        duplicated = features.assign(_target=labels).duplicated()
        keep = ~duplicated.to_numpy()
        features = features.loc[keep].reset_index(drop=True)
        labels = labels[keep]
        source_files = source_files[keep]
    duplicates_removed = before_duplicates - len(features)

    train, validation, test, split_method = _split_indices(
        labels,
        float(config["data"]["test_size"]),
        float(config["data"]["validation_size"]),
        seed,
        source_files if config["data"].get("group_split", True) else None,
        bool(config["data"].get("group_split", True)),
    )
    train_frame = features.iloc[train].copy()
    validation_frame = features.iloc[validation].copy()
    test_frame = features.iloc[test].copy()
    return {
        "name": dataset,
        "train": train_frame,
        "validation": validation_frame,
        "test": test_frame,
        "y_train": labels[train],
        "y_validation": labels[validation],
        "y_test": labels[test],
        "source_train": np.full(len(train), dataset, dtype=object),
        "source_validation": np.full(len(validation), dataset, dtype=object),
        "source_test": np.full(len(test), dataset, dtype=object),
        "report": {
            "dataset": dataset,
            "source": input_report,
            "label_mapping": mapping_report,
            "unknown_rows_dropped": unknown_count,
            "duplicate_rows_removed": duplicates_removed,
            "split_method": split_method,
            "split_sizes": {
                "train": len(train), "validation": len(validation), "test": len(test)
            },
            "split_class_counts": {
                name: {str(label): int(np.sum(labels[idx] == label)) for label in (0, 1)}
                for name, idx in (("train", train), ("validation", validation), ("test", test))
            },
        },
    }


def prepare_datasets(
    dataset_inputs: list[dict[str, Any]],
    config: dict[str, Any],
    output_dir: str | Path,
    seed: int,
) -> list[PreparedDataset]:
    if not dataset_inputs:
        raise DatasetError("No datasets were supplied for preparation.")
    loaded = [
        _load_and_split(
            item["name"], item["path"], config, seed,
            item.get("label_candidates"), item.get("numeric_label_map"),
            item.get("label_rules"), item.get("label_from_parent_directory", False),
            item.get("feature_mode", "canonical"),
        )
        for item in dataset_inputs
    ]
    shared = set(loaded[0]["train"].columns)
    for data in loaded[1:]:
        shared.intersection_update(data["train"].columns)
    # A feature must have a consistent numeric/categorical representation in all
    # environments. Its semantic definition still requires documentation review.
    typed_shared = []
    for feature in sorted(shared):
        types = {
            pd.api.types.is_numeric_dtype(data["train"][feature])
            for data in loaded
        }
        if len(types) == 1:
            typed_shared.append(feature)
    if len(loaded) > 1:
        confirmed = set(config["data"].get("confirmed_shared_features", []))
        if not confirmed:
            raise DatasetError(
                "Cross-dataset feature semantics have not been manually confirmed. "
                "Review docs/DATASET_AUDIT.md and set data.confirmed_shared_features "
                "only for documented, semantically equivalent measurements."
            )
        typed_shared = [feature for feature in typed_shared if feature in confirmed]
    minimum = int(config["data"].get("minimum_shared_features", 1))
    if len(typed_shared) < minimum:
        raise DatasetError(
            "Dataset compatibility gate failed: only "
            f"{len(typed_shared)} consistently typed shared canonical features "
            f"(minimum {minimum}). Candidate: {typed_shared}. Inspect mappings "
            "and dataset documentation; do not zero-fill missing features."
        )
    for data in loaded:
        for split in ("train", "validation", "test"):
            data[split] = data[split][typed_shared].copy()
            for column in data[split].select_dtypes(exclude=[np.number]).columns:
                data[split][column] = data[split][column].astype(object).where(
                    data[split][column].notna(), np.nan
                )
    raw_splits = {
        data["name"]: {
            split: data[split].copy()
            for split in ("train", "validation", "test")
        }
        for data in loaded
    }
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    fitted: dict[str, tuple[Pipeline, list[str], list[str], list[str]]] = {}
    for data in loaded:
        train_frame = data["train"]
        usable = [
            feature for feature in typed_shared
            if train_frame[feature].notna().any()
            and train_frame[feature].nunique(dropna=True) > 1
        ]
        if not usable:
            raise DatasetError(
                f"No non-constant, observed training features remain for {data['name']}."
            )
        for split in ("train", "validation", "test"):
            data[split] = data[split][usable].copy()
        transformer, numeric, categorical = _build_transformer(data["train"])
        transformer.fit(data["train"])
        feature_names = [str(name) for name in transformer.get_feature_names_out()]
        artifact = out / f"{data['name']}_preprocessor_seed{seed}.joblib"
        joblib.dump({
            "preprocessor": transformer,
            "input_feature_names": usable,
            "output_feature_names": feature_names,
            "fit_dataset": data["name"],
            "fit_split": "that dataset's training rows only",
        }, artifact)
        fitted[data["name"]] = (transformer, numeric, categorical, feature_names)
        data["usable_features"] = usable
        data["preprocessor_path"] = str(artifact)
    dimensions = {len(item[3]) for item in fitted.values()}
    feature_schemas = {tuple(item[3]) for item in fitted.values()}
    if len(dimensions) > 1 or len(feature_schemas) > 1:
        raise DatasetError(
            "Dataset preprocessing produced different model input schemas. "
            "Review categorical values and canonical feature mappings."
        )
    prepared = []
    for data in loaded:
        transformer, numeric, categorical, feature_names = fitted[data["name"]]
        X = {
            split: transformer.transform(data[split]).astype(np.float32, copy=False)
            for split in ("train", "validation", "test")
        }
        report = {
            **data["report"],
            "shared_features": data["usable_features"],
            "numeric_features": numeric,
            "categorical_features": categorical,
            "transformed_feature_names": feature_names,
            "preprocessor_path": data["preprocessor_path"],
            "preprocessor_fit_datasets": [data["name"]],
            "preprocessor_fit_split": "training rows only",
            "test_set_not_used_for_fit": True,
            "sampling_applied": data["report"]["source"]["sampling_applied"],
        }
        cross_tests: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for target in loaded:
            if target["name"] == data["name"]:
                continue
            source_frame = raw_splits[target["name"]]["test"][data["usable_features"]]
            cross_tests[target["name"]] = (
                transformer.transform(source_frame).astype(np.float32, copy=False),
                target["y_test"],
            )
        prepared.append(PreparedDataset(
            name=data["name"],
            X_train=X["train"],
            y_train=data["y_train"],
            X_validation=X["validation"],
            y_validation=data["y_validation"],
            X_test=X["test"],
            y_test=data["y_test"],
            feature_names=feature_names,
            preprocessor=transformer,
            report=report,
            source_datasets_train=data["source_train"],
            source_datasets_validation=data["source_validation"],
            source_datasets_test=data["source_test"],
            cross_dataset_tests=cross_tests,
        ))
    return prepared


def prepare_dataset(
    dataset: str,
    path: str | Path,
    config: dict[str, Any],
    output_dir: str | Path,
    seed: int,
    label_candidates: list[str] | None = None,
    numeric_label_map: dict[str, int] | None = None,
    label_rules: dict[str, list[str]] | None = None,
    label_from_parent_directory: bool = False,
    feature_mode: str = "canonical",
) -> PreparedDataset:
    return prepare_datasets(
        [{
            "name": dataset,
            "path": path,
            "label_candidates": label_candidates,
            "numeric_label_map": numeric_label_map,
            "label_rules": label_rules,
            "label_from_parent_directory": label_from_parent_directory,
            "feature_mode": feature_mode,
        }],
        config, output_dir, seed,
    )[0]
