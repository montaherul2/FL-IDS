from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

import numpy as np
import pandas as pd

from flids.reproducibility import write_json


DATASET_SOURCES = {
    "ciciot2023": "https://www.unb.ca/cic/datasets/iotdataset-2023.html",
    "edge_iiotset": "https://doi.org/10.1109/ACCESS.2022.3165809",
    "iot_diad2024": "https://www.unb.ca/cic/datasets/iot-diad-2024.html",
    "datasense-2025": "https://cicresearch.ca/IOTDataset/Datasense/browse.php",
}

# Mappings are deliberately limited to exact names or widely used aliases with
# matching definitions. Similar-looking counters are not treated as equivalent.
# The CICFlowMeter long names below are the same measurements as the short
# names: they come from the CIC IoT-DIAD 2024 flow files, whose columns use
# the CICFlowMeter wording (for example "FIN Flag Count" is the same counter
# as "fin_count"). Directional variants (Fwd/Bwd PSH/URG flags, Fwd/Bwd
# header length, Fwd/Bwd packets/s) are deliberately NOT mapped onto the
# totals: a directional count is not the same measurement as the flow total.
# DataSense window aggregates (network_* / log_data-*) DO have entries
# below — Option B, decided 3 Dec 2026 (see MAPPING.md and
# HARMONISATION_DECISION_2026-12-03.md): semantic mapping WITH full
# disclosure, trio run alongside the 2-dataset control. The warning
# still stands and must stay in the paper's methods, not a footnote:
# a 1-second window aggregate is NOT the same measurement as a
# per-flow value. E.g. network_tcp-flags-syn_count counts SYN packets
# across MANY flows in one 1-second window (mean ~1,041 in the
# 159,033-row train split), while syn_count counts SYNs in ONE flow
# (mean ~7 in DIAD, ~0.3 in CICIoT2023). Same statistic family,
# different thing being counted, and very different scales — the
# scaler is fit on train only, per dataset, so the scale gap is
# handled numerically, but the semantic gap is real and must be
# disclosed. Verdicts per mapping: STRONG (packet_length_* — same
# statistic, only the unit differs), DEFENSIBLE (flow_iat_*,
# *_flag_count — same idea, meaning shifts a bit), WEAK
# (total_fwd/bwd_packets — window src/dst counts, not one flow).
# Derived features (flow_packets_per_s, flow_bytes_per_s,
# total_fwd/bwd_bytes) are NOT mapped here: the alias table can only
# map an existing column 1:1, it cannot compute a value from other
# columns, and none of them would intersect with CICIoT2023 anyway.
# flow_duration is DROPPED: timestamps live only in the raw CSVs, not
# in the frozen splits, and reprocessing raw data is out of scope.
# Never zero-fill a feature to force the trio.
CANONICAL_ALIASES: dict[str, tuple[str, ...]] = {
    "flow_duration": ("flow_duration", "flow duration"),
    "header_length": ("header_length", "header length"),
    "protocol_type": ("protocol_type", "protocol type"),
    "duration": ("duration",),
    "rate": ("rate",),
    "srate": ("srate",),
    "drate": ("drate",),
    "fin_flag_number": ("fin_flag_number",),
    "syn_flag_number": ("syn_flag_number",),
    "rst_flag_number": ("rst_flag_number",),
    "psh_flag_number": ("psh_flag_number",),
    "ack_flag_number": ("ack_flag_number",),
    "ece_flag_number": ("ece_flag_number",),
    "cwr_flag_number": ("cwr_flag_number",),
    "ack_count": ("ack_count", "ack flag count", "network_tcp-flags-ack_count"),
    "syn_count": ("syn_count", "syn flag count", "network_tcp-flags-syn_count"),
    "fin_count": ("fin_count", "fin flag count", "network_tcp-flags-fin_count"),
    "rst_count": ("rst_count", "rst flag count", "network_tcp-flags-rst_count"),
    "urg_count": ("urg_count", "urg flag count", "network_tcp-flags-urg_count"),
    "psh_count": ("psh flag count", "network_tcp-flags-psh_count"),
    "cwr_count": ("cwr flag count",),
    "ece_count": ("ece flag count",),
    "tot_sum": ("tot_sum",),
    "min": ("min",),
    "max": ("max",),
    "avg": ("avg",),
    "std": ("std",),
    "tot_size": ("tot_size",),
    "iat": ("iat",),
    "number": ("number",),
    "magnitude": ("magnitude", "magnitue"),
    "flow_duration_us": ("flow duration us", "flow_duration_us"),
    "total_fwd_packets": (
        "total forward packets", "tot fwd pkts", "total_fwd_packets",
        "total fwd packet", "network_packets_src_count",
    ),
    "total_bwd_packets": ("total backward packets", "tot bwd pkts", "total_bwd_packets",
                          "network_packets_dst_count"),
    "total_fwd_bytes": (
        "total length of fwd packets",
        "total length fwd packets",
        "total_fwd_bytes",
        "total length of fwd packet",
    ),
    "total_bwd_bytes": (
        "total length of bwd packets",
        "total length bwd packets",
        "total_bwd_bytes",
        "total length of bwd packet",
    ),
    "flow_packets_per_s": ("flow packets per second", "flow_packets_per_s", "flow packets/s"),
    "flow_bytes_per_s": ("flow bytes per second", "flow_bytes_per_s", "flow bytes/s"),
    "fwd_packet_length_mean": ("fwd packet length mean", "fwd_packet_length_mean"),
    "bwd_packet_length_mean": ("bwd packet length mean", "bwd_packet_length_mean"),
    "fwd_packet_length_max": ("fwd packet length max",),
    "fwd_packet_length_min": ("fwd packet length min",),
    "fwd_packet_length_std": ("fwd packet length std",),
    "bwd_packet_length_max": ("bwd packet length max",),
    "bwd_packet_length_min": ("bwd packet length min",),
    "bwd_packet_length_std": ("bwd packet length std",),
    "packet_length_mean": ("packet length mean", "packet_length_mean",
                           "network_packet-size_avg"),
    "packet_length_std": ("packet length std", "packet_length_std",
                          "network_packet-size_std_deviation"),
    "packet_length_min": ("packet length min", "network_packet-size_min"),
    "packet_length_max": ("packet length max", "network_packet-size_max"),
    "packet_length_variance": ("packet length variance",),
    "flow_iat_mean": ("flow iat mean", "flow_iat_mean", "network_time-delta_avg"),
    "flow_iat_std": ("flow iat std", "flow_iat_std", "network_time-delta_std_deviation"),
    "flow_iat_max": ("flow iat max",),
    "flow_iat_min": ("flow iat min",),
    "fwd_iat_total": ("fwd iat total",),
    "fwd_iat_mean": ("fwd iat mean",),
    "fwd_iat_std": ("fwd iat std",),
    "fwd_iat_max": ("fwd iat max",),
    "fwd_iat_min": ("fwd iat min",),
    "bwd_iat_total": ("bwd iat total",),
    "bwd_iat_mean": ("bwd iat mean",),
    "bwd_iat_std": ("bwd iat std",),
    "bwd_iat_max": ("bwd iat max",),
    "bwd_iat_min": ("bwd iat min",),
    "down_up_ratio": ("down/up ratio",),
    "average_packet_size": ("average packet size",),
    "fwd_segment_size_avg": ("fwd segment size avg",),
    "bwd_segment_size_avg": ("bwd segment size avg",),
    "fwd_seg_size_min": ("fwd seg size min",),
    "active_mean": ("active mean",),
    "active_std": ("active std",),
    "active_max": ("active max",),
    "active_min": ("active min",),
    "idle_mean": ("idle mean",),
    "idle_std": ("idle std",),
    "idle_max": ("idle max",),
    "idle_min": ("idle min",),
    "fwd_init_win_bytes": ("fwd init win bytes",),
    "bwd_init_win_bytes": ("bwd init win bytes",),
    "fwd_act_data_pkts": ("fwd act data pkts",),
    "subflow_fwd_packets": ("subflow fwd packets",),
    "subflow_fwd_bytes": ("subflow fwd bytes",),
    "subflow_bwd_packets": ("subflow bwd packets",),
    "subflow_bwd_bytes": ("subflow bwd bytes",),
    "fwd_bytes_bulk_avg": ("fwd bytes/bulk avg",),
    "fwd_packet_bulk_avg": ("fwd packet/bulk avg",),
    "fwd_bulk_rate_avg": ("fwd bulk rate avg",),
    "bwd_bytes_bulk_avg": ("bwd bytes/bulk avg",),
    "bwd_packet_bulk_avg": ("bwd packet/bulk avg",),
    "bwd_bulk_rate_avg": ("bwd bulk rate avg",),
}

_TARGET_NAMES = {
    "label", "labels", "class", "category", "attack", "attacktype",
    "attacklabel", "target", "isattack", "labelorig", "labeloriginal",
}
_BENIGN = {"benign", "benigntraffic", "normal", "normaltraffic", "legitimate"}
_ATTACK_TOKENS = (
    "ddos", "dos", "flood", "mirai", "recon", "scan", "spoof", "mitm",
    "injection", "password", "brute", "ransomware", "backdoor", "xss",
    "malware", "attack", "uploading", "fingerprinting", "vulnerability",
    "exploit", "botnet", "web",
)


class DatasetError(ValueError):
    """Raised for invalid, unavailable, or incompatible dataset inputs."""


def normalize_name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def _is_identifier(value: Any) -> bool:
    name = normalize_name(value)
    exact = {
        "ip", "mac", "srcip", "sourceip", "dstip", "destinationip",
        "srcmac", "sourcemac", "dstmac", "destinationmac",
    }
    return (
        name in exact
        or name.startswith(("flowid", "deviceid", "sessionid", "captureid", "filename"))
        or any(token in name for token in ("timestamp", "datetime", "ipaddress",
                                           "macaddress", "sourcehost", "destinationhost"))
    )


def discover_files(path: str | Path) -> list[Path]:
    root = Path(path).expanduser()
    if root.is_file():
        candidates = [root]
    elif root.is_dir():
        candidates = sorted(item for item in root.rglob("*") if item.is_file())
    else:
        raise FileNotFoundError(f"Dataset path does not exist: {root}")
    files = [
        item for item in candidates
        if item.suffix.lower() in {".csv", ".parquet", ".pq"}
        or item.name.lower().endswith(".csv.gz")
    ]
    if not files:
        raise DatasetError(f"No supported CSV or Parquet files found under {root}")
    return files


def iter_table_chunks(path: str | Path, chunk_size: int = 100_000) -> Iterator[pd.DataFrame]:
    target = Path(path)
    if target.name.lower().endswith(".csv.gz") or target.suffix.lower() == ".csv":
        yield from pd.read_csv(target, chunksize=chunk_size, low_memory=False)
        return
    try:
        import pyarrow.parquet as pq
    except ImportError as error:
        raise RuntimeError("Reading Parquet requires pyarrow; install project requirements.") from error
    parquet_file = pq.ParquetFile(target)
    for batch in parquet_file.iter_batches(batch_size=chunk_size):
        yield batch.to_pandas()


def _column_mapping(columns: list[Any]) -> dict[str, tuple[str, str]]:
    normalized = {normalize_name(column): str(column) for column in columns}
    result: dict[str, tuple[str, str]] = {}
    for canonical, aliases in CANONICAL_ALIASES.items():
        match = next(
            (normalized[normalize_name(alias)] for alias in aliases
             if normalize_name(alias) in normalized),
            None,
        )
        if match is not None:
            result[canonical] = (match, "exact name" if normalize_name(match) == normalize_name(canonical)
                                 else f"documented alias of {canonical}")
    return result


def _label_column(columns: list[Any], candidates: list[str] | None = None) -> str:
    normalized = {normalize_name(column): str(column) for column in columns}
    for candidate in candidates or []:
        if normalize_name(candidate) in normalized:
            return normalized[normalize_name(candidate)]
    for name in ("attacklabel", "label", "attacktype", "class", "category", "attack"):
        if name in normalized:
            return normalized[name]
    raise DatasetError(f"No recognized label column among: {[str(c) for c in columns]}")


def _resolve_label_column(
    columns: list[Any],
    candidates: list[str] | None = None,
    label_from_parent_directory: bool = False,
) -> str:
    try:
        return _label_column(columns, candidates)
    except DatasetError:
        if label_from_parent_directory and "_source_label" in columns:
            return "_source_label"
        raise


def map_binary_labels(
    labels: pd.Series,
    dataset: str,
    numeric_label_map: dict[str, int] | None = None,
    label_rules: dict[str, list[str]] | None = None,
) -> tuple[pd.Series, dict[str, Any]]:
    numeric_map = {str(key): int(value) for key, value in (numeric_label_map or {}).items()}
    normalized_benign = {
        normalize_name(value)
        for value in (label_rules or {}).get("benign_values", _BENIGN)
    }
    attack_values = [
        normalize_name(value)
        for value in (label_rules or {}).get("attack_values", _ATTACK_TOKENS)
        if normalize_name(value) not in {"0", "1"}
    ]
    mapped: list[int | None] = []
    counts: Counter[str] = Counter()
    unknown: Counter[str] = Counter()
    source_to_binary: dict[str, int] = {}
    for raw in labels:
        key = str(raw).strip()
        normalized = normalize_name(key)
        if key in numeric_map:
            value = numeric_map[key]
        elif _mapped_numeric_label(key, numeric_map) is not None:
            value = _mapped_numeric_label(key, numeric_map)
        elif normalized in normalized_benign:
            value = 0
        elif normalized in attack_values or any(
            token != "attack" and token in normalized for token in attack_values
        ):
            value = 1
        else:
            value = None
            unknown[key] += 1
        mapped.append(value)
        if value is not None:
            counts[key] += 1
            source_to_binary[key] = value
    result = pd.Series(mapped, index=labels.index, name="target", dtype="Int64")
    return result, {
        "dataset": dataset,
        "source_to_binary": dict(sorted(source_to_binary.items())),
        "unknown_label_counts": dict(sorted(unknown.items())),
        "class_distribution_including_known": dict(sorted(counts.items())),
        "unknown_rows": int(sum(unknown.values())),
    }


def _mapped_numeric_label(value: str, numeric_map: dict[str, int]) -> int | None:
    try:
        numeric_value = float(value)
    except ValueError:
        return None
    for source, target in numeric_map.items():
        try:
            if numeric_value == float(source):
                return target
        except ValueError:
            continue
    return None


def _native_feature_frame(
    frame: pd.DataFrame,
    label_column: str,
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Use each dataset's own numeric columns instead of a shared schema.

    This is for per-dataset benchmarks where no cross-dataset model is trained.
    Only mostly-numeric columns are kept; target-derived columns and obvious
    identifiers are excluded. Non-numeric list-like columns (for example
    DataSense IP/MAC/port string lists) are reported but not used.
    """
    features = pd.DataFrame(index=frame.index)
    report: list[dict[str, Any]] = []
    label_key = normalize_name(label_column)
    for source in frame.columns:
        key = normalize_name(source)
        if key == label_key or key in _TARGET_NAMES or _is_identifier(source):
            report.append({
                "source": str(source), "canonical": str(source), "rule": "native",
                "status": "excluded", "reason": "target-derived or identifier-like column",
            })
            continue
        values = frame[source]
        non_null = int(values.notna().sum())
        if non_null == 0:
            continue
        numeric = pd.to_numeric(values, errors="coerce")
        numeric_non_null = int(numeric.notna().sum())
        if numeric_non_null >= max(1, int(0.9 * non_null)):
            features[str(source)] = numeric
            report.append({
                "source": str(source), "canonical": str(source), "rule": "native",
                "dtype": "numeric", "status": "mapped",
            })
        else:
            report.append({
                "source": str(source), "canonical": str(source), "rule": "native",
                "status": "excluded", "reason": "non-numeric column in native mode",
            })
    return features, report


def canonicalize_frame(
    frame: pd.DataFrame,
    dataset: str,
    label_candidates: list[str] | None = None,
    numeric_label_map: dict[str, int] | None = None,
    label_rules: dict[str, list[str]] | None = None,
    label_from_parent_directory: bool = False,
    feature_mode: str = "canonical",
) -> tuple[pd.DataFrame, pd.Series, dict[str, Any]]:
    if feature_mode not in {"canonical", "native"}:
        raise DatasetError(
            f"Unknown feature_mode {feature_mode!r}; expected 'canonical' or 'native'."
        )
    label_column = _resolve_label_column(
        list(frame.columns), label_candidates, label_from_parent_directory
    )
    target, label_report = map_binary_labels(
        frame[label_column], dataset, numeric_label_map, label_rules
    )
    if feature_mode == "native":
        features, report = _native_feature_frame(frame, label_column)
        if not len(features.columns):
            raise DatasetError(
                f"No numeric native features found for dataset {dataset}."
            )
        return features, target, {
            "dataset": dataset,
            "feature_mode": "native",
            "label_column": label_column,
            "label_report": label_report,
            "feature_mapping": report,
            "feature_names": list(features.columns),
        }
    mapping = _column_mapping(list(frame.columns))
    features = pd.DataFrame(index=frame.index)
    report = []
    for canonical, (source, rule) in mapping.items():
        if normalize_name(source) in _TARGET_NAMES or _is_identifier(source):
            report.append({
                "source": source, "canonical": canonical, "rule": rule, "status": "excluded",
                "reason": "target-derived or identifier-like column",
            })
            continue
        values = frame[source]
        numeric = pd.to_numeric(values, errors="coerce")
        # A non-numeric protocol field is retained categorically; other mappings
        # remain unsupported rather than being coerced into misleading values.
        if numeric.notna().sum() >= max(1, int(0.5 * values.notna().sum())):
            features[canonical] = numeric
            dtype = "numeric"
        else:
            features[canonical] = values.astype("string")
            dtype = "categorical"
        report.append({
            "source": source, "canonical": canonical, "rule": rule, "dtype": dtype,
            "status": "mapped",
        })
    if not len(features.columns):
        raise DatasetError(f"No documented canonical features found for dataset {dataset}.")
    return features, target, {
        "dataset": dataset,
        "feature_mode": "canonical",
        "label_column": label_column,
        "label_report": label_report,
        "feature_mapping": report,
        "feature_names": list(features.columns),
    }


def load_dataset_frame(
    path: str | Path,
    chunk_size: int = 100_000,
    sample_rows: int | None = None,
    random_state: int = 42,
    label_from_parent_directory: bool = False,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    if sample_rows is not None and sample_rows < 1:
        raise ValueError("sample_rows must be positive.")
    files = discover_files(path)
    chunks: list[pd.DataFrame] = []
    total_rows = 0
    sampled = sample_rows is not None
    rng = np.random.default_rng(random_state)
    sample_keys = np.empty(0, dtype=np.float64)
    for file_path in files:
        for chunk in iter_table_chunks(file_path, chunk_size):
            total_rows += len(chunk)
            chunk["_source_file"] = file_path.name
            if label_from_parent_directory:
                chunk["_source_label"] = file_path.parent.name
            if sample_rows is None:
                chunks.append(chunk)
            else:
                priorities = rng.random(len(chunk))
                if chunks:
                    combined = pd.concat([chunks[0], chunk], ignore_index=True, sort=False)
                    combined_keys = np.concatenate((sample_keys, priorities))
                else:
                    combined = chunk.reset_index(drop=True)
                    combined_keys = priorities
                keep = min(sample_rows, len(combined))
                chosen = np.argpartition(combined_keys, keep - 1)[:keep]
                chunks = [combined.iloc[chosen].reset_index(drop=True)]
                sample_keys = combined_keys[chosen]
    if not chunks:
        raise DatasetError(f"No rows found under {path}")
    frame = (
        chunks[0].reset_index(drop=True)
        if sample_rows is not None
        else pd.concat(chunks, ignore_index=True, sort=False, copy=False)
    )
    return frame, {
        "files": [str(file) for file in files],
        "input_rows": total_rows,
        "loaded_rows": len(frame),
        "explicit_sample_rows": sample_rows if sampled else None,
        "sampling_applied": bool(sampled and total_rows > sample_rows),
        "fingerprint": [
            {"path": str(file.resolve()), "size_bytes": file.stat().st_size,
             "modified_time_ns": file.stat().st_mtime_ns}
            for file in files
        ],
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def acquire_dataset(
    dataset: str,
    destination: str | Path,
    direct_url: str | None = None,
    kaggle_slug: str | None = None,
) -> dict[str, Any]:
    target_dir = Path(destination)
    target_dir.mkdir(parents=True, exist_ok=True)
    existing = discover_files(target_dir) if any(target_dir.rglob("*")) else []
    if existing:
        return {"dataset": dataset, "status": "already_present", "files": [str(p) for p in existing]}
    if direct_url:
        filename = Path(urllib.parse.urlparse(direct_url).path).name or f"{dataset}.download"
        output = target_dir / filename
        partial = output.with_suffix(output.suffix + ".part")
        offset = partial.stat().st_size if partial.exists() else 0
        request = urllib.request.Request(
            direct_url,
            headers={"Range": f"bytes={offset}-"} if offset else {},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            status = getattr(response, "status", 200)
            mode = "ab" if offset and status == 206 else "wb"
            with partial.open(mode) as handle:
                shutil.copyfileobj(response, handle)
        if partial.stat().st_size == 0:
            raise DatasetError(f"Download produced an empty file: {direct_url}")
        with partial.open("rb") as handle:
            prefix = handle.read(512).lstrip().lower()
        if prefix.startswith((b"<!doctype html", b"<html")):
            raise DatasetError("Download returned an HTML page, not a dataset file.")
        os.replace(partial, output)
        return {
            "dataset": dataset, "status": "downloaded", "source": direct_url,
            "files": [{"path": str(output), "size_bytes": output.stat().st_size,
                       "sha256": _sha256(output)}],
        }
    if kaggle_slug:
        command = ["kaggle", "datasets", "download", "-d", kaggle_slug, "--unzip", "-p", str(target_dir)]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        if result.returncode:
            raise DatasetError(
                "Kaggle download failed. Attach the dataset in notebook settings or configure "
                f"authorized Kaggle credentials. {result.stderr.strip()}"
            )
        files = discover_files(target_dir)
        return {
            "dataset": dataset, "status": "downloaded", "source": f"kaggle:{kaggle_slug}",
            "files": [{"path": str(p), "size_bytes": p.stat().st_size, "sha256": _sha256(p)}
                      for p in files],
        }
    return {
        "dataset": dataset, "status": "manual_action_required", "files": [],
        "message": "Provide a local path, a verified direct archive URL, or a Kaggle dataset identifier.",
    }


def _hashes_and_duplicates(
    chunks: Iterator[pd.DataFrame],
    temp_dir: Path,
    label_candidates: list[str] | None = None,
    label_from_parent_directory: bool = False,
    check_duplicates: bool = True,
) -> tuple[
    int, int | None, Counter[str], dict[str, str], list[pd.DataFrame],
    Counter[str], Counter[str], dict[str, Any], dict[str, Any],
]:
    path: Path | None = None
    connection: sqlite3.Connection | None = None
    if check_duplicates:
        fd, db_name = tempfile.mkstemp(
            prefix="flids-profile-", suffix=".sqlite", dir=temp_dir
        )
        os.close(fd)
        path = Path(db_name)
        connection = sqlite3.connect(path)
    labels: Counter[str] = Counter()
    missing: Counter[str] = Counter()
    infinite: Counter[str] = Counter()
    dtypes: dict[str, str] = {}
    samples: list[pd.DataFrame] = []
    distinct: dict[str, set[str]] = {}
    unique_capped: set[str] = set()
    file_stats: dict[str, dict[str, Any]] = {}
    rows = 0
    duplicate_count = 0
    try:
        if connection is not None:
            connection.execute("CREATE TABLE hashes (value TEXT PRIMARY KEY)")
        for frame in chunks:
            rows += len(frame)
            source_file = str(frame.attrs.get("source_file", "unknown"))
            file_stats.setdefault(source_file, {"rows": 0, "class_distribution": Counter()})
            file_stats[source_file]["rows"] += len(frame)
            for column in frame.columns:
                dtypes.setdefault(str(column), str(frame[column].dtype))
                missing[str(column)] += int(frame[column].isna().sum())
                values = distinct.setdefault(str(column), set())
                if len(values) < 5000:
                    for value in frame[column].dropna().astype(str).unique():
                        if len(values) == 5000:
                            unique_capped.add(str(column))
                            break
                        values.add(value)
            candidate = _resolve_label_column(
                list(frame.columns), label_candidates, label_from_parent_directory
            )
            counts = frame[candidate].astype(str).value_counts(dropna=False).to_dict()
            labels.update(counts)
            file_stats[source_file]["class_distribution"].update(counts)
            numeric = frame.select_dtypes(include=[np.number])
            if len(numeric):
                infinite.update({
                    str(column): int(np.isinf(
                        numeric[column].to_numpy(dtype=float, na_value=np.nan)
                    ).sum())
                    for column in numeric
                })
            if connection is not None:
                row_hashes = pd.util.hash_pandas_object(frame, index=False).astype("uint64")
                for value in row_hashes:
                    cursor = connection.execute(
                        "INSERT OR IGNORE INTO hashes(value) VALUES (?)", (str(int(value)),)
                    )
                    if cursor.rowcount == 0:
                        duplicate_count += 1
            if len(numeric) and sum(map(len, samples)) < 50_000:
                take = min(len(numeric), 5_000)
                samples.append(numeric.sample(n=take, random_state=42))
        if connection is not None:
            connection.commit()
        serialized_files = {
            name: {
                "rows": int(values["rows"]),
                "class_distribution": dict(values["class_distribution"]),
            }
            for name, values in file_stats.items()
        }
        return (
            rows, duplicate_count if check_duplicates else None,
            labels, dtypes, samples, missing, infinite,
            serialized_files,
            {
                "distinct_values_sampled": {key: len(values) for key, values in distinct.items()},
                "unique_count_capped_columns": sorted(unique_capped),
            },
        )
    finally:
        if connection is not None:
            connection.close()
        if path is not None:
            path.unlink(missing_ok=True)


def profile_dataset(
    dataset: str,
    path: str | Path,
    chunk_size: int = 100_000,
    correlation_sample_rows: int = 50_000,
    label_candidates: list[str] | None = None,
    label_from_parent_directory: bool = False,
    check_duplicates: bool = True,
    sample_rows_per_file: int | None = None,
    hash_files: bool = True,
) -> dict[str, Any]:
    if sample_rows_per_file is not None and sample_rows_per_file < 1:
        raise ValueError("sample_rows_per_file must be positive.")
    files = discover_files(path)
    temp_dir = Path(tempfile.gettempdir())
    started_at = time.monotonic()
    progress = {"file_index": 0, "file_name": "starting", "sampled_rows": 0}
    stop_progress = threading.Event()

    def report_progress() -> None:
        while not stop_progress.wait(1):
            elapsed = int(time.monotonic() - started_at)
            print(
                f"[audit] {dataset}: file {progress['file_index']}/{len(files)} "
                f"{progress['file_name']}; {progress['sampled_rows']:,} rows processed; "
                f"{elapsed}s elapsed",
                flush=True,
            )

    print(
        f"[audit] {dataset}: profiling {len(files)} files "
        f"(limit={sample_rows_per_file or 'full scan'} rows/file)",
        flush=True,
    )
    progress_thread = threading.Thread(target=report_progress, daemon=True)
    progress_thread.start()

    def frames() -> Iterator[pd.DataFrame]:
        for file_index, file in enumerate(files, start=1):
            progress["file_index"] = file_index
            progress["file_name"] = file.name
            read_chunk_size = (
                chunk_size if sample_rows_per_file is None
                else min(chunk_size, sample_rows_per_file)
            )
            file_rows = 0
            for chunk in iter_table_chunks(file, read_chunk_size):
                if sample_rows_per_file is not None:
                    remaining = sample_rows_per_file - file_rows
                    if remaining <= 0:
                        break
                    chunk = chunk.iloc[:remaining]
                chunk.attrs["source_file"] = file.name
                if label_from_parent_directory:
                    chunk["_source_label"] = file.parent.name
                progress["sampled_rows"] += len(chunk)
                yield chunk
                file_rows += len(chunk)
                if sample_rows_per_file is not None and file_rows >= sample_rows_per_file:
                    break
            print(
                f"[audit] {dataset}: completed file {file_index}/{len(files)} "
                f"{file.name} ({file_rows:,} rows sampled)",
                flush=True,
            )

    # Profile's known label candidates are used in preference order per dataset.
    try:
        (
            rows, duplicates, labels, dtypes, samples, missing, infinite,
            file_stats, uniqueness,
        ) = _hashes_and_duplicates(
            frames(), temp_dir, label_candidates, label_from_parent_directory,
            check_duplicates,
        )
    finally:
        stop_progress.set()
        progress_thread.join()
    first_chunk_size = min(chunk_size, 1000)
    if sample_rows_per_file is not None:
        first_chunk_size = min(first_chunk_size, sample_rows_per_file)
    first = next(iter_table_chunks(files[0], first_chunk_size))
    if label_from_parent_directory:
        first["_source_label"] = files[0].parent.name
    label_column = _resolve_label_column(
        list(first.columns), label_candidates, label_from_parent_directory
    )
    identifiers = [column for column in first.columns if _is_identifier(column)]
    numeric_columns = [column for column, dtype in dtypes.items()
                       if pd.api.types.is_numeric_dtype(pd.Series([], dtype=dtype))]
    categorical_count = len(dtypes) - len(numeric_columns)
    constants: list[str] = []
    if samples:
        sample = pd.concat(samples, ignore_index=True).head(correlation_sample_rows)
        constants = [str(column) for column in sample.columns if sample[column].nunique(dropna=False) <= 1]
        correlation = sample.corr(numeric_only=True).abs()
        correlation_pairs = []
        for left_index, left in enumerate(correlation.columns):
            for right in correlation.columns[left_index + 1:]:
                value = float(correlation.loc[left, right])
                if np.isfinite(value) and value >= 0.95:
                    correlation_pairs.append({"left": str(left), "right": str(right), "abs_r": value})
    else:
        correlation_pairs = []
    mapping = _column_mapping(list(first.columns))
    all_mappings = []
    for canonical, aliases in CANONICAL_ALIASES.items():
        match = mapping.get(canonical)
        if match:
            source, rule = match
            all_mappings.append({
                "source": source, "canonical": canonical, "dtype": dtypes.get(source),
                "rule": rule, "status": "mapped",
            })
        else:
            all_mappings.append({
                "source": None, "canonical": canonical, "dtype": None,
                "rule": None, "status": "unsupported_or_missing",
            })
    file_records = []
    for file in files:
        record = {"name": file.name, "size_bytes": file.stat().st_size}
        if hash_files:
            print(f"[audit] {dataset}: hashing {file.name}", flush=True)
            record["sha256"] = _sha256(file)
        file_records.append(record)

    row_action = "sampled" if sample_rows_per_file is not None else "scanned"
    print(
        f"[audit] {dataset}: profile complete; {rows:,} rows {row_action} "
        f"across {len(files)} files",
        flush=True,
    )
    return {
        "dataset": dataset,
        "source": DATASET_SOURCES.get(dataset, "user-supplied local dataset"),
        "acquisition_date_utc": datetime.now(timezone.utc).isoformat(),
        "path": str(Path(path)),
        "files": file_records,
        "file_count": len(files),
        "acquisition_status": "present_and_readable",
        "processing_status": "not_processed",
        "rows": rows if sample_rows_per_file is None else None,
        "sampled_rows": rows,
        "sample_rows_per_file": sample_rows_per_file,
        "class_distribution_scope": (
            "full" if sample_rows_per_file is None else "sampled"
        ),
        "file_hashes_computed": hash_files,
        "columns": len(dtypes),
        "column_names": list(dtypes),
        "dtypes": dtypes,
        "unique_values": uniqueness,
        "missing_values": dict(missing),
        "missing_value_total": int(sum(missing.values())),
        "infinite_values": dict(infinite),
        "infinite_value_total": int(sum(infinite.values())),
        "duplicate_rows": duplicates,
        "duplicate_check_performed": check_duplicates,
        "label_column": label_column,
        "label_source": (
            "parent_directory" if label_column == "_source_label" else "column"
        ),
        "class_distribution": dict(labels),
        "file_level_statistics": file_stats,
        "numeric_feature_count": len(numeric_columns),
        "categorical_feature_count": categorical_count,
        "potential_identifier_columns": identifiers,
        "constant_columns_sampled": constants,
        "high_correlation_pairs_abs_0_95_sampled": correlation_pairs,
        "correlation_sample_limit": correlation_sample_rows,
        "canonical_feature_mapping": all_mappings,
    }


def audit_datasets(
    config: dict[str, Any],
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    root = Path.cwd()
    profiles: dict[str, Any] = {}
    failures: dict[str, str] = {}
    enabled = config["datasets"]["enabled"]
    entries = config["datasets"].get("entries", {})
    for dataset in enabled:
        dataset_config = entries.get(dataset, {})
        path = Path(dataset_config.get("path", root / "data" / "raw" / dataset))
        if not path.is_absolute():
            path = root / path
        try:
            profiles[dataset] = profile_dataset(
                dataset, path,
                chunk_size=int(config["data"]["chunk_size"]),
                correlation_sample_rows=int(config["data"]["correlation_sample_rows"]),
                label_candidates=dataset_config.get("label_columns"),
                label_from_parent_directory=dataset_config.get(
                    "label_from_parent_directory", False
                ),
                check_duplicates=bool(config["data"].get(
                    "audit_exact_duplicate_check", False
                )),
                sample_rows_per_file=config["data"].get(
                    "audit_sample_rows_per_file"
                ),
                hash_files=bool(config["data"].get("audit_file_sha256", False)),
            )
        except (FileNotFoundError, DatasetError, OSError, ValueError) as error:
            failures[dataset] = str(error)
    common = set.intersection(*(
        {
            item["canonical"] for item in profile["canonical_feature_mapping"]
            if item["status"] == "mapped"
        }
        for profile in profiles.values()
    )) if profiles else set()
    minimum = int(config["data"]["minimum_shared_features"])
    compatibility = {
        "datasets_audited": list(profiles),
        "missing_or_failed_datasets": failures,
        "shared_canonical_features": sorted(common),
        "minimum_shared_features": minimum,
        "confirmed_shared_features": config["data"].get("confirmed_shared_features", []),
        "cross_dataset_compatible": (
            len(profiles) >= 2
            and not failures
            and len(common) >= minimum
            and len(config["data"].get("confirmed_shared_features", [])) >= minimum
            and set(config["data"].get("confirmed_shared_features", [])).issubset(common)
        ),
        "limitation": (
            "Name-based candidate overlap is only a screening result. The configured "
            "confirmed_shared_features must be checked against both dataset schemas and "
            "documentation before cross-dataset training."
        ),
    }
    result = {"profiles": profiles, "compatibility": compatibility}
    out = Path(output_dir or config["project"]["output_dir"])
    reports = out / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    metadata_dir = Path(config["project"].get("data_dir", "data")) / "metadata"
    metadata_dir.mkdir(parents=True, exist_ok=True)
    write_json(reports / "dataset_profile.json", result)
    write_json(metadata_dir / "dataset_manifest.json", {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "datasets": profiles,
        "failures": failures,
        "failed_datasets": {
            name: {"acquisition_status": "unavailable", "processing_status": "not_started",
                   "error": failure}
            for name, failure in failures.items()
        },
    })
    lines = ["# Dataset profile and compatibility audit", ""]
    for name, profile in profiles.items():
        mapped_features = ", ".join(sorted(
            item["canonical"] for item in profile["canonical_feature_mapping"]
            if item["status"] == "mapped"
        ))
        row_summary = (
            f"{profile['rows']:,} scanned rows"
            if profile["rows"] is not None
            else (
                f"{profile['sampled_rows']:,} sampled rows "
                f"(up to {profile['sample_rows_per_file']:,} per file)"
            )
        )
        count_label = (
            "Class counts" if profile["class_distribution_scope"] == "full"
            else "Sampled class counts"
        )
        lines += [
            f"## {name}", "",
            f"- Rows: {row_summary}; columns: {profile['columns']}; files: {profile['file_count']}.",
            f"- Label column: `{profile['label_column']}`.",
            f"- {count_label}: `{json.dumps(profile['class_distribution'], sort_keys=True)}`.",
            (
                f"- Duplicate row hashes detected: {profile['duplicate_rows']:,}."
                if profile["duplicate_rows"] is not None
                else "- Exact duplicate-row check: not run."
            ),
            f"- Candidate canonical features: {mapped_features}.",
            "",
        ]
    for name, failure in failures.items():
        lines += [f"## {name}: unavailable", "", f"- {failure}", ""]
    lines += [
        "## Compatibility", "",
        f"- Candidate shared features: {', '.join(compatibility['shared_canonical_features']) or '(none)'}.",
        f"- Minimum required: {minimum}.",
        f"- Candidate compatibility result: **{compatibility['cross_dataset_compatible']}**.",
        f"- {compatibility['limitation']}", "",
    ]
    (reports / "dataset_profile.md").write_text("\n".join(lines), encoding="utf-8")
    return result
