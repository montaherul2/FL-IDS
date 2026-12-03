from __future__ import annotations

import csv
import gzip
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

from flids.data import DatasetError
from flids.reproducibility import write_json


EXTRACTOR_VERSION = 1
FEATURE_COLUMNS = (
    "frame_length_bytes",
    "ip_packet_length_bytes",
    "ip_protocol_number",
    "ip_ttl",
    "transport_payload_length_bytes",
    "inter_arrival_seconds",
    "is_tcp",
    "is_udp",
    "is_icmp",
    "tcp_flag_fin",
    "tcp_flag_syn",
    "tcp_flag_rst",
    "tcp_flag_psh",
    "tcp_flag_ack",
    "tcp_flag_urg",
    "tcp_flag_ece",
    "tcp_flag_cwr",
)
OUTPUT_COLUMNS = (*FEATURE_COLUMNS, "Label")
_TCP_FLAG_MASKS = {
    "tcp_flag_fin": 0x01,
    "tcp_flag_syn": 0x02,
    "tcp_flag_rst": 0x04,
    "tcp_flag_psh": 0x08,
    "tcp_flag_ack": 0x10,
    "tcp_flag_urg": 0x20,
    "tcp_flag_ece": 0x40,
    "tcp_flag_cwr": 0x80,
}


def _tokens(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", value.lower())


def _contains_phrase(value: str, phrase: str) -> bool:
    value_tokens = _tokens(value)
    phrase_tokens = _tokens(phrase)
    if not phrase_tokens or len(phrase_tokens) > len(value_tokens):
        return False
    width = len(phrase_tokens)
    return any(
        value_tokens[index:index + width] == phrase_tokens
        for index in range(len(value_tokens) - width + 1)
    )


def _capture_label(
    capture: Path,
    root: Path,
    label_rules: dict[str, list[str]],
) -> tuple[int, str]:
    benign_values = [
        value for value in label_rules.get("benign_values", [])
        if not str(value).strip().isdigit()
    ]
    attack_values = [
        value for value in label_rules.get("attack_values", [])
        if not str(value).strip().isdigit()
    ]
    directory = capture.parent
    while True:
        benign_match = any(_contains_phrase(directory.name, str(value)) for value in benign_values)
        attack_match = any(_contains_phrase(directory.name, str(value)) for value in attack_values)
        if benign_match and attack_match:
            raise DatasetError(
                f"Ambiguous benign/attack capture directory {directory}; "
                "review the dataset label rules."
            )
        if benign_match:
            return 0, directory.name
        if attack_match:
            return 1, directory.name
        if directory == root:
            break
        directory = directory.parent
    raise DatasetError(
        f"Cannot determine the binary label for PCAP {capture}. Place it under a "
        "directory whose name matches an explicit benign_values or attack_values "
        "entry in configs/datasets.yaml."
    )


def _packet_features(packet: Any, previous_timestamp: float | None) -> tuple[dict[str, Any], float]:
    from scapy.layers.inet import ICMP, IP, TCP, UDP
    from scapy.layers.inet6 import IPv6

    timestamp = float(packet.time)
    ip = packet.getlayer(IP)
    ipv6 = packet.getlayer(IPv6)
    tcp = packet.getlayer(TCP)
    udp = packet.getlayer(UDP)
    icmp = packet.getlayer(ICMP)
    icmpv6 = next(
        (
            packet.getlayer(layer)
            for layer in packet.layers()
            if layer.__name__.startswith("ICMPv6")
        ),
        None,
    )
    is_icmp = icmp is not None or icmpv6 is not None
    transport = tcp or udp or icmp or icmpv6

    if ip is not None:
        ip_protocol_number = int(ip.proto)
        ip_packet_length = int(ip.len) if ip.len is not None else len(bytes(ip))
        ip_ttl = int(ip.ttl)
    elif ipv6 is not None:
        ip_protocol_number = int(ipv6.nh)
        ip_packet_length = (
            int(ipv6.plen) + 40 if ipv6.plen is not None else len(bytes(ipv6))
        )
        ip_ttl = int(ipv6.hlim)
    else:
        ip_protocol_number = None
        ip_packet_length = None
        ip_ttl = None

    row: dict[str, Any] = {
        "frame_length_bytes": len(bytes(packet)),
        "ip_packet_length_bytes": ip_packet_length,
        "ip_protocol_number": ip_protocol_number,
        "ip_ttl": ip_ttl,
        "transport_payload_length_bytes": (
            len(bytes(transport.payload)) if transport is not None else None
        ),
        "inter_arrival_seconds": (
            timestamp - previous_timestamp if previous_timestamp is not None else None
        ),
        "is_tcp": int(tcp is not None),
        "is_udp": int(udp is not None),
        "is_icmp": int(is_icmp),
    }
    tcp_flags = int(tcp.flags) if tcp is not None else 0
    row.update({
        column: int(bool(tcp_flags & mask))
        for column, mask in _TCP_FLAG_MASKS.items()
    })
    return row, timestamp


def _output_path(capture: Path, root: Path, output_root: Path) -> Path:
    relative = capture.relative_to(root)
    return output_root / relative.with_suffix(".csv.gz")


def extract_dataset_pcaps(
    dataset: str,
    source_root: str | Path,
    output_root: str | Path,
    label_rules: dict[str, list[str]],
    max_packets_per_capture: int | None = None,
) -> dict[str, Any]:
    try:
        from scapy.utils import PcapReader
    except ImportError as error:
        raise RuntimeError(
            "PCAP extraction requires Scapy; install the project requirements."
        ) from error

    root = Path(source_root).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"PCAP source directory does not exist: {root}")
    if max_packets_per_capture is not None and max_packets_per_capture < 1:
        raise ValueError("max_packets_per_capture must be positive when provided.")

    captures = sorted(
        path for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in {".pcap", ".pcapng"}
    )
    if not captures:
        raise DatasetError(f"No .pcap or .pcapng captures found under {root}")

    output = Path(output_root).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "extraction_manifest.json"
    previous_manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.is_file() else {}
    )
    previous_captures = previous_manifest.get("captures", {})
    expected_outputs = {
        _output_path(capture, root, output).resolve()
        for capture in captures
    }
    existing_outputs = {
        path.resolve() for path in output.rglob("*.csv.gz") if path.is_file()
    }
    stale_outputs = sorted(existing_outputs - expected_outputs)
    if stale_outputs:
        raise DatasetError(
            "Derived PCAP output contains stale CSV files that do not match the "
            f"current capture set: {[str(path) for path in stale_outputs[:5]]}. "
            "Choose a clean output directory to avoid mixing datasets."
        )

    manifest: dict[str, Any] = {
        "dataset": dataset,
        "source_root": str(root),
        "extractor_version": EXTRACTOR_VERSION,
        "feature_columns": list(FEATURE_COLUMNS),
        "label_column": "Label",
        "label_encoding": {"benign": 0, "attack": 1},
        "label_granularity": "capture",
        "label_assignment": "nearest_matching_parent_directory",
        "max_packets_per_capture": max_packets_per_capture,
        "captures": {},
    }
    started_at = time.monotonic()
    progress: dict[str, Any] = {"capture": "starting", "packets": 0}
    stop_progress = threading.Event()

    def report_progress() -> None:
        while not stop_progress.wait(1):
            elapsed = int(time.monotonic() - started_at)
            print(
                f"[pcap] {dataset}: {progress['capture']}; "
                f"{progress['packets']:,} packets; {elapsed}s elapsed",
                flush=True,
            )

    print(
        f"[pcap] {dataset}: extracting {len(captures)} captures "
        f"(packet limit={max_packets_per_capture or 'none'})",
        flush=True,
    )
    progress_thread = threading.Thread(target=report_progress, daemon=True)
    progress_thread.start()
    try:
        for index, capture in enumerate(captures, start=1):
            relative = capture.relative_to(root)
            key = relative.as_posix()
            destination = _output_path(capture, root, output)
            destination.parent.mkdir(parents=True, exist_ok=True)
            label, label_directory = _capture_label(capture, root, label_rules)
            old_record = previous_captures.get(key, {})
            source_is_unchanged = (
                old_record.get("source_size_bytes") == capture.stat().st_size
                and old_record.get("source_modified_time_ns") == capture.stat().st_mtime_ns
                and old_record.get("max_packets_per_capture") == max_packets_per_capture
                and old_record.get("extractor_version") == EXTRACTOR_VERSION
            )
            if (
                source_is_unchanged
                and destination.is_file()
                and destination.stat().st_size == old_record.get("output_size_bytes")
            ):
                manifest["captures"][key] = old_record
                print(
                    f"[pcap] {dataset}: skipped unchanged capture {index}/{len(captures)} "
                    f"{relative.as_posix()}",
                    flush=True,
                )
                continue

            temporary = destination.with_suffix(destination.suffix + ".part")
            packet_count = 0
            previous_timestamp: float | None = None
            progress["capture"] = relative.as_posix()
            progress["packets"] = 0
            try:
                with gzip.open(temporary, "wt", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS)
                    writer.writeheader()
                    with PcapReader(str(capture)) as reader:
                        for packet in reader:
                            if (
                                max_packets_per_capture is not None
                                and packet_count >= max_packets_per_capture
                            ):
                                break
                            features, previous_timestamp = _packet_features(
                                packet, previous_timestamp
                            )
                            writer.writerow({**features, "Label": label})
                            packet_count += 1
                            progress["packets"] = packet_count
                if packet_count == 0:
                    raise DatasetError(f"PCAP contains no packets: {capture}")
                os.replace(temporary, destination)
            finally:
                if temporary.exists():
                    temporary.unlink()

            record = {
                "source_path": str(relative),
                "source_size_bytes": capture.stat().st_size,
                "source_modified_time_ns": capture.stat().st_mtime_ns,
                "source_label_directory": label_directory,
                "binary_label": label,
                "output_path": str(destination.relative_to(output)),
                "output_size_bytes": destination.stat().st_size,
                "packet_count": packet_count,
                "max_packets_per_capture": max_packets_per_capture,
                "extractor_version": EXTRACTOR_VERSION,
            }
            manifest["captures"][key] = record
            write_json(manifest_path, manifest)
            print(
                f"[pcap] {dataset}: completed capture {index}/{len(captures)} "
                f"{relative.as_posix()} ({packet_count:,} packets; label={label})",
                flush=True,
            )
    finally:
        stop_progress.set()
        progress_thread.join()

    manifest["total_packets"] = sum(
        int(record["packet_count"]) for record in manifest["captures"].values()
    )
    manifest["capture_count"] = len(manifest["captures"])
    manifest["limited_extraction"] = max_packets_per_capture is not None
    write_json(manifest_path, manifest)
    return manifest
