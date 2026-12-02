"""Dataset loading and preprocessing for the FL-IDS experiments."""

from pathlib import Path
import re
from typing import Any

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight


LABELS = (
    "benign",
    "dos_ddos",
    "recon",
    "brute_force",
    "spoofing_mitm",
    "malware_botnet",
    "web_other",
)
MAX_ROWS = 300000

FEATURES = (
    "flow_duration",
    "protocol",
    "src_port",
    "dst_port",
    "total_fwd_packets",
    "total_bwd_packets",
    "total_fwd_bytes",
    "total_bwd_bytes",
    "flow_bytes_per_s",
    "flow_packets_per_s",
    "fwd_packet_length_mean",
    "bwd_packet_length_mean",
    "packet_length_mean",
    "packet_length_std",
    "packet_length_min",
    "packet_length_max",
    "flow_iat_mean",
    "flow_iat_std",
    "fwd_iat_mean",
    "bwd_iat_mean",
    "fin_flag_count",
    "syn_flag_count",
    "rst_flag_count",
    "psh_flag_count",
    "ack_flag_count",
    "urg_flag_count",
    "active_mean",
    "idle_mean",
)

_DATASET_KEYS = {
    "d1_ciciot2023": "d1_ciciot2023",
    "ciciot2023": "d1_ciciot2023",
    "d2_diad2024": "d2_diad2024",
    "ciciotdiad2024": "d2_diad2024",
    "diad2024": "d2_diad2024",
    "d3_datasense2025": "d3_datasense2025",
    "datasense2025": "d3_datasense2025",
    "ciciiot2025": "d3_datasense2025",
    "datasenseciciiot2025": "d3_datasense2025",
}

_FEATURE_ALIASES = {
    "flow_duration": ("duration", "flow duration", "flow duration us"),
    "protocol": ("protocol type", "proto"),
    "src_port": ("source port", "srcport", "sourceport"),
    "dst_port": ("destination port", "dstport", "destinationport"),
    "total_fwd_packets": (
        "total forward packets",
        "tot fwd pkts",
        "fwd packets",
    ),
    "total_bwd_packets": (
        "total backward packets",
        "tot bwd pkts",
        "bwd packets",
    ),
    "total_fwd_bytes": (
        "total length of fwd packets",
        "total length fwd packets",
        "fwd bytes",
    ),
    "total_bwd_bytes": (
        "total length of bwd packets",
        "total length bwd packets",
        "bwd bytes",
    ),
    "flow_bytes_per_s": ("flow bytes s", "flow bytes per second", "bytes per second"),
    "flow_packets_per_s": ("flow packets s", "flow packets per second", "rate"),
    "fwd_packet_length_mean": (
        "fwd packet length mean",
        "fwd packet length mean",
        "mean fwd segment size",
    ),
    "bwd_packet_length_mean": (
        "bwd packet length mean",
        "mean bwd segment size",
    ),
    "packet_length_mean": ("average packet size", "avg", "mean packet length"),
    "packet_length_std": ("packet length std", "std packet length"),
    "packet_length_min": ("min packet length", "min"),
    "packet_length_max": ("max packet length", "max"),
    "flow_iat_mean": ("flow iat mean", "flow iat", "iat"),
    "flow_iat_std": ("flow iat std",),
    "fwd_iat_mean": ("fwd iat mean", "fwd iat"),
    "bwd_iat_mean": ("bwd iat mean", "bwd iat"),
    "fin_flag_count": ("fin flag number", "fin flag count"),
    "syn_flag_count": ("syn flag number", "syn flag count"),
    "rst_flag_count": ("rst flag number", "rst flag count"),
    "psh_flag_count": ("psh flag number", "psh flag count"),
    "ack_flag_count": ("ack flag number", "ack flag count"),
    "urg_flag_count": ("urg flag number", "urg flag count"),
    "active_mean": ("active mean", "active mean time"),
    "idle_mean": ("idle mean", "idle mean time"),
}

_LABEL_COLUMNS = {
    "label",
    "labels",
    "class",
    "category",
    "attack",
    "attacktype",
    "attackcategory",
    "trafficlabel",
}


def _normalize_name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def _resolve_dataset_path(dataset: str | Path, data_dir: str | Path) -> Path:
    candidate = Path(dataset).expanduser()
    if candidate.exists():
        return candidate

    key = _DATASET_KEYS.get(_normalize_name(dataset))
    if key is None:
        raise ValueError(f"Unknown dataset name or path: {dataset}")
    base = Path(data_dir).expanduser()
    if base.name == key and base.is_dir():
        return base
    keyed_dir = base / key
    if keyed_dir.exists():
        return keyed_dir
    return keyed_dir


def load_dataset(
    dataset: str | Path,
    data_dir: str | Path = "data/raw",
    cap: int = 300000,
    random_state: int = 42,
) -> pd.DataFrame:
    """Load one dataset from a CSV/Parquet file or its configured raw directory."""
    if cap < 1:
        raise ValueError("cap must be a positive integer")
    cap = min(cap, MAX_ROWS)
    path = _resolve_dataset_path(dataset, data_dir)
    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = sorted(
            item
            for item in path.iterdir()
            if item.is_file() and item.suffix.lower() in {".csv", ".parquet"}
        )
    else:
        raise FileNotFoundError(f"No dataset file or directory found for {dataset}: {path}")
    if not files:
        raise FileNotFoundError(f"No CSV or Parquet files found in {path}")

    frames = []
    for file_path in files:
        if file_path.suffix.lower() == ".parquet":
            frames.append(pd.read_parquet(file_path))
        else:
            frames.append(pd.read_csv(file_path, low_memory=False))
    frame = pd.concat(frames, ignore_index=True, sort=False)
    if len(frame) > cap:
        frame = frame.sample(n=cap, random_state=random_state)
    return frame.reset_index(drop=True)


def _find_label_column(frame: pd.DataFrame, label_col: str | None = None) -> str:
    if label_col is not None:
        if label_col not in frame.columns:
            raise ValueError(f"Label column {label_col!r} is not present in the dataset")
        return label_col
    for column in frame.columns:
        if _normalize_name(column) in _LABEL_COLUMNS:
            return column
    raise ValueError(
        "Could not identify a label column; pass its name using label_col"
    )


def harmonize_labels(labels: pd.Series | list[Any] | np.ndarray) -> pd.Series:
    """Map dataset-specific attack names onto the shared seven-label taxonomy."""
    values = labels if isinstance(labels, pd.Series) else pd.Series(labels)

    def map_label(value: Any) -> str:
        text = str(value).strip().lower()
        normalized = re.sub(r"[^a-z0-9]+", " ", text).strip()
        if normalized in {
            "benign",
            "benign traffic",
            "benigntraffic",
            "normal",
            "normal traffic",
        }:
            return "benign"
        if any(
            term in normalized
            for term in ("brute force", "bruteforce", "credential", "password attack")
        ):
            return "brute_force"
        if any(term in normalized for term in ("spoof", "mitm", "man in the middle", "arp poisoning")):
            return "spoofing_mitm"
        if any(term in normalized for term in ("malware", "botnet", "mirai", "command and control")) or normalized == "c2":
            return "malware_botnet"
        if any(term in normalized for term in ("recon", "scan", "probing", "fingerprint")):
            return "recon"
        if any(term in normalized for term in ("dos", "ddos", "denial of service", "flood")):
            return "dos_ddos"
        if any(term in normalized for term in ("web", "http", "sql injection", "xss", "injection")):
            return "web_other"
        return "web_other"

    return values.map(map_label).rename(values.name)


def _is_identifier(column: Any) -> bool:
    normalized = _normalize_name(column)
    if normalized.startswith("flowid") or normalized in {"timestamp", "time", "datetime", "date"}:
        return True
    if re.search(
        r"(?:^|[^a-z0-9])(timestamp|datetime|date|time)(?:$|[^a-z0-9])",
        str(column).lower(),
    ):
        return True
    if normalized in {"ip", "mac"}:
        return True
    address_column = "ip" in normalized and any(
        token in normalized for token in ("src", "source", "dst", "destination", "address")
    )
    mac_column = "mac" in normalized and any(
        token in normalized for token in ("src", "source", "dst", "destination", "address")
    )
    return address_column or mac_column or any(
        token in normalized
        for token in ("ipaddress", "sourceip", "srcip", "destinationip", "dstip", "macaddress", "sourcemac", "srcmac", "destinationmac", "dstmac")
    ) or normalized in {"ip", "mac"}


def _harmonize_features(frame: pd.DataFrame) -> pd.DataFrame:
    columns_by_name: dict[str, Any] = {}
    for column in frame.columns:
        columns_by_name.setdefault(_normalize_name(column), column)

    result = pd.DataFrame(index=frame.index)
    for feature in FEATURES:
        candidates = (feature, *_FEATURE_ALIASES.get(feature, ()))
        source = next(
            (
                columns_by_name[_normalize_name(candidate)]
                for candidate in candidates
                if _normalize_name(candidate) in columns_by_name
            ),
            None,
        )
        if source is None:
            result[feature] = 0.0
        else:
            result[feature] = pd.to_numeric(frame[source], errors="coerce")
    return result


def preprocess_dataset(
    dataset: str | Path | pd.DataFrame,
    data_dir: str | Path = "data/raw",
    label_col: str | None = None,
    cap: int = 300000,
    random_state: int = 42,
) -> dict[str, Any]:
    """Clean, harmonize, split, scale, and weight one dataset.

    Returned feature splits are NumPy arrays in ``FEATURES`` order. Labels remain
    strings from ``LABELS``; the imputer, scaler, and training class weights are
    included for reuse and inspection.
    """
    if cap < 1:
        raise ValueError("cap must be a positive integer")
    cap = min(cap, MAX_ROWS)
    frame = dataset.copy() if isinstance(dataset, pd.DataFrame) else load_dataset(
        dataset, data_dir=data_dir, cap=cap, random_state=random_state
    )
    label_name = _find_label_column(frame, label_col)

    # Step 1: clean invalid/missing rows and remove duplicate observations.
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna().drop_duplicates()
    if len(frame) > cap:
        frame = frame.sample(n=cap, random_state=random_state)
    if frame.empty:
        raise ValueError("No rows remain after cleaning the dataset")

    # Step 2: remove network identifiers before constructing the shared schema.
    identifier_columns = [column for column in frame.columns if _is_identifier(column)]
    frame = frame.drop(columns=identifier_columns)
    if label_name not in frame.columns:
        raise ValueError(f"Label column {label_name!r} was removed as an identifier")

    # Step 3-4: harmonize feature names and labels.
    y = harmonize_labels(frame[label_name])
    X = _harmonize_features(frame.drop(columns=[label_name]))
    if y.nunique() < 2:
        raise ValueError("At least two label classes are required for stratified splitting")

    # Step 5: reserve 20% for test, then 10% overall for validation.
    counts = y.value_counts()
    if (counts < 3).any():
        rare_labels = counts[counts < 3].index.tolist()
        raise ValueError(
            "Each class needs at least three rows for stratified splitting; "
            f"too few rows for {rare_labels}"
        )
    indices = np.arange(len(y))
    train_indices, remainder_indices = train_test_split(
        indices,
        test_size=0.30,
        random_state=random_state,
        stratify=y.to_numpy(),
    )
    validation_indices, test_indices = train_test_split(
        remainder_indices,
        test_size=(2.0 / 3.0),
        random_state=random_state,
        stratify=y.iloc[remainder_indices].to_numpy(),
    )

    X_train = X.iloc[train_indices].copy()
    X_validation = X.iloc[validation_indices].copy()
    X_test = X.iloc[test_indices].copy()
    y_train = y.iloc[train_indices].reset_index(drop=True)
    y_validation = y.iloc[validation_indices].reset_index(drop=True)
    y_test = y.iloc[test_indices].reset_index(drop=True)

    # Step 6: learn all imputation and scaling parameters from training rows only.
    empty_train_features = X_train.columns[X_train.isna().all()]
    for feature in empty_train_features:
        X_train[feature] = 0.0
        X_validation[feature] = 0.0
        X_test[feature] = 0.0
    imputer = SimpleImputer(strategy="median")
    X_train_imputed = imputer.fit_transform(X_train)
    X_validation_imputed = imputer.transform(X_validation)
    X_test_imputed = imputer.transform(X_test)
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_imputed)
    X_validation_scaled = scaler.transform(X_validation_imputed)
    X_test_scaled = scaler.transform(X_test_imputed)

    # Step 7: compute balanced class weights from training labels only.
    classes = np.unique(y_train.to_numpy())
    weights = compute_class_weight(
        class_weight="balanced",
        classes=classes,
        y=y_train.to_numpy(),
    )
    class_weights = {label: float(weight) for label, weight in zip(classes, weights)}

    return {
        "X_train": X_train_scaled,
        "X_validation": X_validation_scaled,
        "X_test": X_test_scaled,
        "y_train": y_train,
        "y_validation": y_validation,
        "y_test": y_test,
        "feature_names": list(FEATURES),
        "imputer": imputer,
        "scaler": scaler,
        "class_weights": class_weights,
    }
