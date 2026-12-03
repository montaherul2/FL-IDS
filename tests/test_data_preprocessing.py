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


def test_parent_directory_labels_are_used_for_profile_and_preparation(tmp_path):
    root = tmp_path / "ciciot"
    benign_dir = root / "Benign_Final"
    attack_dir = root / "DDoS-ACK_Fragmentation"
    benign_dir.mkdir(parents=True)
    attack_dir.mkdir()
    _sample_frame(20).drop(columns="Label").to_csv(
        benign_dir / "benign.csv", index=False
    )
    _sample_frame(20).drop(columns="Label").to_csv(
        attack_dir / "attack.csv", index=False
    )

    profile = profile_dataset(
        "ciciot2023", root, chunk_size=7, label_from_parent_directory=True
    )
    assert profile["label_column"] == "_source_label"
    assert profile["label_source"] == "parent_directory"
    assert profile["class_distribution"] == {
        "Benign_Final": 20,
        "DDoS-ACK_Fragmentation": 20,
    }

    research_config = load_config("configs/research.yaml")
    entry = research_config["datasets"]["entries"]["ciciot2023"]
    assert entry["label_from_parent_directory"] is True
    config = load_config("configs/smoke.yaml")
    config["data"]["group_split"] = False
    prepared = prepare_dataset(
        "ciciot2023",
        root,
        config,
        tmp_path / "prepared",
        seed=42,
        label_candidates=entry["label_columns"],
        numeric_label_map=entry["numeric_label_map"],
        label_rules=entry["label_rules"],
        label_from_parent_directory=entry["label_from_parent_directory"],
    )
    labels = np.concatenate([
        prepared.y_train, prepared.y_validation, prepared.y_test
    ])
    assert np.bincount(labels, minlength=2).tolist() == [20, 20]


def test_dataset_profile_can_skip_expensive_duplicate_check(tmp_path):
    source = tmp_path / "sample.csv"
    _sample_frame(20).to_csv(source, index=False)

    result = profile_dataset(
        "synthetic_iot", source, check_duplicates=False
    )

    assert result["duplicate_rows"] is None
    assert result["duplicate_check_performed"] is False


def test_dataset_profile_sample_mode_is_explicit_and_bounded(tmp_path):
    source = tmp_path / "sample.csv"
    _sample_frame(40).to_csv(source, index=False)

    result = profile_dataset(
        "synthetic_iot",
        source,
        sample_rows_per_file=7,
        check_duplicates=False,
        hash_files=False,
    )

    assert result["rows"] is None
    assert result["sampled_rows"] == 7
    assert result["class_distribution_scope"] == "sampled"
    assert result["files"] == [{"name": "sample.csv", "size_bytes": source.stat().st_size}]
    assert result["file_hashes_computed"] is False


def test_dataset_profile_emits_flushed_file_progress(tmp_path, capsys):
    source = tmp_path / "sample.csv"
    _sample_frame(10).to_csv(source, index=False)

    profile_dataset(
        "synthetic_iot",
        source,
        sample_rows_per_file=3,
        check_duplicates=False,
        hash_files=False,
    )

    output = capsys.readouterr().out
    assert "[audit] synthetic_iot: profiling 1 files" in output
    assert "completed file 1/1 sample.csv (3 rows sampled)" in output
    assert "profile complete; 3 rows sampled across 1 files" in output


def test_all_observed_ciciot_parent_labels_have_explicit_binary_mappings():
    source_labels = [
        "Benign_Final",
        "Backdoor_Malware",
        "BrowserHijacking",
        "CommandInjection",
        "DDoS-ACK_Fragmentation",
        "DDoS-HTTP_Flood",
        "DDoS-ICMP_Flood",
        "DDoS-ICMP_Fragmentation",
        "DDoS-PSHACK_FLOOD",
        "DDoS-RSTFINFLOOD",
        "DDoS-SYN_Flood",
        "DDoS-SlowLoris",
        "DDoS-SynonymousIP_Flood",
        "DDoS-TCP_Flood",
        "DDoS-UDP_Flood",
        "DDoS-UDP_Fragmentation",
        "DNS_Spoofing",
        "DictionaryBruteForce",
        "DoS-HTTP_Flood",
        "DoS-SYN_Flood",
        "DoS-TCP_Flood",
        "DoS-UDP_Flood",
        "MITM-ArpSpoofing",
        "Mirai-greeth_flood",
        "Mirai-greip_flood",
        "Mirai-udpplain",
        "Recon-HostDiscovery",
        "Recon-OSScan",
        "Recon-PingSweep",
        "Recon-PortScan",
        "SqlInjection",
        "Uploading_Attack",
        "VulnerabilityScan",
        "XSS",
    ]
    config = load_config("configs/research.yaml")
    rules = config["datasets"]["entries"]["ciciot2023"]["label_rules"]
    mapped, report = map_binary_labels(
        pd.Series(source_labels), "ciciot2023", label_rules=rules
    )

    assert mapped.notna().all()
    assert mapped.iloc[0] == 0
    assert mapped.iloc[1:].eq(1).all()
    assert report["unknown_label_counts"] == {}
