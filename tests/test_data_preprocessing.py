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


def test_native_mode_uses_own_numeric_features_and_drops_lists():
    frame = _sample_frame(20)
    frame["custom_metric"] = np.linspace(0.0, 1.0, 20)
    frame["list_like"] = ["[1, 2, 3]"] * 20
    features, labels, report = canonicalize_frame(
        frame, "synthetic_iot", ["Label"], feature_mode="native"
    )
    assert report["feature_mode"] == "native"
    assert set(features.columns) == {
        "flow_duration", "rate", "syn_flag_number", "custom_metric",
    }
    assert "protocol_type" not in features
    assert "list_like" not in features
    assert "source_ip" not in features
    assert labels.notna().all()


def test_native_mode_survives_preparation(tmp_path):
    frame = _sample_frame(200)
    frame["custom_metric"] = np.linspace(0.0, 1.0, 200)
    source = tmp_path / "native.csv"
    frame.to_csv(source, index=False)
    config = load_config("configs/smoke.yaml")
    config["data"]["group_split"] = False
    prepared = prepare_dataset(
        "synthetic_iot", source, config, tmp_path / "artifacts", seed=42,
        label_candidates=["Label"], feature_mode="native",
    )
    assert prepared.X_train.shape[1] == 4
    assert "custom_metric" in prepared.feature_names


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


def test_research_config_enables_full_trio():
    """One person runs all three trio datasets in one run.

    The default research config must enable the full trio with one
    client per dataset (dataset_based partition), Edge only as an
    opt-in extra, and the data-source priority website-first with the
    GitHub splits as fallback.
    """
    config = load_config("configs/research.yaml")
    assert config["datasets"]["enabled"] == [
        "ciciot2023", "iot_diad2024", "datasense-2025",
    ]
    assert "edge_iiotset" not in config["datasets"]["enabled"]
    assert config["datasets"]["source_priority"] == ["website", "github_splits"]
    assert config["clients"]["num_clients"] == 3
    assert "dataset_based" in config["clients"]["partition_methods"]


def test_harmonized_trio_labels_map_without_unknowns():
    """The repo's processed splits carry the harmonized 7-class `label`.

    Regression test for the DIAD label bug: the raw DIAD CSVs' `Label`
    column is literally `NeedManualLabel` in every row, so a loader that
    reads `Label` first drops every DIAD row as unknown. With the fixed
    specs (`label` first, all seven harmonized values in attack_values),
    every harmonized label maps cleanly for all three trio datasets.
    DIAD must never list `Label` as a candidate at all, and DataSense
    raw files fall back to `label2` (its raw CSVs have no `Label`).
    """
    config = load_config("configs/research.yaml")
    assert "Label" not in config["datasets"]["entries"]["iot_diad2024"]["label_columns"]
    assert "label2" in config["datasets"]["entries"]["datasense-2025"]["label_columns"]
    harmonized = ["benign", "dos_ddos", "recon", "brute_force",
                  "spoofing_mitm", "malware_botnet", "web_other"]
    for name in ("ciciot2023", "iot_diad2024", "datasense-2025"):
        entry = config["datasets"]["entries"][name]
        assert entry["label_columns"][0] == "label"
        mapped, report = map_binary_labels(
            pd.Series(harmonized), name,
            entry["numeric_label_map"], entry["label_rules"],
        )
        assert mapped.tolist() == [0, 1, 1, 1, 1, 1, 1]
        assert report["unknown_label_counts"] == {}


def test_frozen_repo_splits_are_used_verbatim(tmp_path):
    """A directory holding train/validation/test files must not be re-split.

    The repo ships frozen 70/10/20 splits; re-splitting them would mix
    held-out test rows back into training. Sizes here are deliberately
    uneven (60/20/20) so a re-split would be visible.
    """
    config = load_config("configs/smoke.yaml")
    config["data"]["group_split"] = False
    for split, rows in (("train", 60), ("validation", 20), ("test", 20)):
        frame = _sample_frame(rows)
        frame.to_csv(tmp_path / f"{split}.csv", index=False)
    prepared = prepare_dataset(
        "synthetic_iot", tmp_path, config, tmp_path / "out", 42, ["Label"],
    )
    assert len(prepared.y_train) == 60
    assert len(prepared.y_validation) == 20
    assert len(prepared.y_test) == 20
    assert prepared.report["split_method"] == "frozen-repo-split"
    assert prepared.report["frozen_split_files"] == {
        "train": "train.csv", "validation": "validation.csv", "test": "test.csv",
    }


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
