import numpy as np
import pandas as pd
import pytest

from flids.config import load_config
from flids.data import DatasetError, canonicalize_frame, map_binary_labels, profile_dataset
from flids.preprocessing import _split_indices, prepare_dataset


def _sample_frame(rows=200):
    rng = np.random.default_rng(42)
    labels = np.tile(["Benign", "DoS"], rows // 2)
    return pd.DataFrame({
        "flow_duration": rng.normal(3.0, 0.3, rows),
        "rate": rng.normal(10.0, 2.0, rows),
        "syn_flag_number": rng.integers(0, 2, rows),
        "protocol_type": rng.choice(["tcp", "udp"], rows),
        "source_ip": [f"203.0.113.{i % 250}" for i in range(rows)],
        "Label": labels,
    })


def test_unknown_labels_are_not_silently_attacks():
    mapped, report = map_binary_labels(
        pd.Series(["Benign", "DDoS", "unreviewed_attack"]), "test"
    )
    assert mapped.iloc[:2].tolist() == [0, 1]
    assert pd.isna(mapped.iloc[2])
    assert report["unknown_label_counts"] == {"unreviewed_attack": 1}


def test_research_dataset_rules_are_loaded_and_applied():
    config = load_config("configs/research.yaml")
    rules = config["datasets"]["entries"]["edge_iiotset"]["label_rules"]
    mapped, _ = map_binary_labels(
        pd.Series(["Normal", "DDoS", "unreviewed_attack"]),
        "edge_iiotset",
        config["datasets"]["entries"]["edge_iiotset"]["numeric_label_map"],
        rules,
    )
    assert mapped.iloc[:2].tolist() == [0, 1]
    assert pd.isna(mapped.iloc[2])


def test_canonical_features_exclude_identifiers_and_keep_mapping():
    frame = _sample_frame(20)
    features, labels, report = canonicalize_frame(frame, "synthetic_iot", ["Label"])
    assert "flow_duration" in features
    assert "rate" in features
    assert "source_ip" not in features
    assert labels.notna().all()
    assert report["label_column"] == "Label"


def test_preprocessor_fits_only_training_rows(tmp_path):
    frame = _sample_frame(200)
    source = tmp_path / "synthetic.csv"
    frame.to_csv(source, index=False)
    config = load_config("configs/smoke.yaml")
    config["data"]["group_split"] = False
    prepared = prepare_dataset(
        "synthetic_iot", source, config, tmp_path / "artifacts", seed=42,
        label_candidates=["Label"],
    )
    train, _, _, _ = _split_indices(
        np.tile(np.array([0, 1]), 100), 0.20, 0.10, 42,
        prefer_group_split=False,
    )
    expected = frame.iloc[train][["flow_duration", "rate", "syn_flag_number"]].mean().to_numpy()
    scaler = (
        prepared.preprocessor.named_steps["transform"]
        .named_transformers_["numeric"].named_steps["scaler"]
    )
    assert np.allclose(scaler.mean_, expected)
    assert prepared.report["test_set_not_used_for_fit"] is True
    assert len(prepared.y_train) + len(prepared.y_validation) + len(prepared.y_test) == 200
    assert prepared.X_train.dtype == np.float32


def test_preprocessor_rejects_unknown_labels(tmp_path):
    frame = _sample_frame(40)
    frame.loc[0, "Label"] = "unreviewed_label"
    source = tmp_path / "unknown.csv"
    frame.to_csv(source, index=False)
    config = load_config("configs/smoke.yaml")
    config["data"]["group_split"] = False
    with pytest.raises(DatasetError, match="unknown labels"):
        prepare_dataset("synthetic_iot", source, config, tmp_path / "out", 7, ["Label"])


def test_dataset_profile_reports_file_counts_and_duplicates(tmp_path):
    frame = _sample_frame(40)
    frame = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    path = tmp_path / "sample.csv"
    frame.to_csv(path, index=False)
    result = profile_dataset(
        "synthetic_iot", path, chunk_size=11, label_candidates=["Label"]
    )
    assert result["rows"] == 41
    assert result["duplicate_rows"] >= 1
    assert result["file_count"] == 1
    assert result["file_level_statistics"]["sample.csv"]["rows"] == 41
