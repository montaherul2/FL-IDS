import json

import pandas as pd
import pytest

from flids.config import load_config
from flids.data import audit_datasets, canonicalize_frame
from flids.pcap import FEATURE_COLUMNS, extract_dataset_pcaps


def test_pcap_research_config_inherits_shared_extractor_schema():
    config = load_config("configs/research_pcap.yaml")

    assert config["datasets"]["entries"]["ciciot2023"]["path"] == (
        "data/derived/pcap/ciciot2023"
    )
    assert config["datasets"]["entries"]["edge_iiotset"]["path"] == (
        "data/derived/pcap/edge_iiotset"
    )
    assert config["data"]["confirmed_shared_features"] == list(FEATURE_COLUMNS)
    assert config["data"]["remove_duplicates"] is False
    assert config["data"]["require_complete_pcap_extraction"] is True


def test_pcap_extractor_streams_common_features_and_capture_labels(tmp_path):
    pytest.importorskip("scapy")
    from scapy.layers.inet import IP, TCP, UDP
    from scapy.layers.l2 import Ether
    from scapy.packet import Raw
    from scapy.utils import wrpcap

    source = tmp_path / "source"
    benign_dir = source / "File 1 (Normal traffic)" / "PCAP"
    attack_dir = source / "File 2 (Attack traffic)" / "PCAP"
    benign_dir.mkdir(parents=True)
    attack_dir.mkdir(parents=True)
    ethernet = {"src": "00:00:00:00:00:01", "dst": "00:00:00:00:00:02"}
    benign = Ether(**ethernet) / IP(ttl=61) / TCP(flags="SA") / Raw(load=b"hello")
    benign.time = 10.0
    benign_next = Ether(**ethernet) / IP(ttl=61) / UDP() / Raw(load=b"world")
    benign_next.time = 10.25
    attack = Ether(**ethernet) / IP(ttl=42) / TCP(flags="FPA") / Raw(load=b"attack")
    attack.time = 20.0
    wrpcap(str(benign_dir / "normal.pcap"), [benign, benign_next])
    wrpcap(str(attack_dir / "ddos.pcap"), [attack])

    output = tmp_path / "derived"
    rules = {
        "benign_values": ["normal", "benign"],
        "attack_values": ["attack traffic", "ddos"],
    }
    manifest = extract_dataset_pcaps("sample", source, output, rules)

    assert manifest["capture_count"] == 2
    assert manifest["total_packets"] == 3
    assert manifest["feature_columns"] == list(FEATURE_COLUMNS)
    assert manifest["captures"]["File 1 (Normal traffic)/PCAP/normal.pcap"][
        "binary_label"
    ] == 0
    assert manifest["captures"]["File 2 (Attack traffic)/PCAP/ddos.pcap"][
        "binary_label"
    ] == 1

    frames = [
        pd.read_csv(path)
        for path in sorted(output.rglob("*.csv.gz"))
    ]
    assert len(frames) == 2
    assert all(list(frame.columns) == [*FEATURE_COLUMNS, "Label"] for frame in frames)
    benign_frame = next(frame for frame in frames if frame["Label"].eq(0).all())
    assert benign_frame["Label"].tolist() == [0, 0]
    assert benign_frame.loc[0, "ip_protocol_number"] == 6
    assert benign_frame.loc[0, "ip_ttl"] == 61
    assert benign_frame.loc[0, "tcp_flag_syn"] == 1
    assert benign_frame.loc[0, "tcp_flag_ack"] == 1
    assert benign_frame.loc[1, "inter_arrival_seconds"] == pytest.approx(0.25)

    canonical_features, labels, _ = canonicalize_frame(
        pd.concat(frames, ignore_index=True),
        "sample",
        label_candidates=["Label"],
        numeric_label_map={"0": 0, "1": 1},
    )
    assert set(canonical_features.columns) == set(FEATURE_COLUMNS)
    assert set(labels.astype(int)) == {0, 1}
    saved_manifest = json.loads(
        (output / "extraction_manifest.json").read_text(encoding="utf-8")
    )
    assert saved_manifest["total_packets"] == 3


def test_pcap_extractor_marks_bounded_output_as_limited(tmp_path):
    pytest.importorskip("scapy")
    from scapy.layers.inet import IP, UDP
    from scapy.layers.l2 import Ether
    from scapy.utils import wrpcap

    source = tmp_path / "source"
    normal_dir = source / "Normal"
    normal_dir.mkdir(parents=True)
    packets = [
        Ether(src="00:00:00:00:00:01", dst="00:00:00:00:00:02") / IP() / UDP()
        for _ in range(3)
    ]
    for index, packet in enumerate(packets):
        packet.time = float(index + 1)
    wrpcap(str(normal_dir / "normal.pcap"), packets)

    output = tmp_path / "derived"
    manifest = extract_dataset_pcaps(
        "ciciot2023",
        source,
        output,
        {"benign_values": ["normal"], "attack_values": ["attack"]},
        max_packets_per_capture=1,
    )

    assert manifest["limited_extraction"] is True
    assert manifest["total_packets"] == 1
    frame = pd.read_csv(next(output.rglob("*.csv.gz")))
    assert len(frame) == 1

    config = load_config("configs/research_pcap.yaml")
    config["datasets"]["enabled"] = ["ciciot2023"]
    config["datasets"]["entries"]["ciciot2023"]["path"] = str(output)
    config["project"]["output_dir"] = str(tmp_path / "results")
    config["project"]["data_dir"] = str(tmp_path / "data")
    audit = audit_datasets(config)
    failure = audit["compatibility"]["missing_or_failed_datasets"]["ciciot2023"]
    assert "bounded PCAP extraction" in failure
