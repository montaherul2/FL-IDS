from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from flids.config import load_config
from flids.pcap import FEATURE_COLUMNS, extract_dataset_pcaps


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract one shared packet feature schema from CICIoT2023 and Edge-IIoTset PCAPs."
    )
    parser.add_argument("--config", default="configs/research.yaml")
    parser.add_argument("--ciciot-root", required=True, help="Extracted CICIoT2023 PCAP directory.")
    parser.add_argument("--edge-root", required=True, help="Extracted Edge-IIoTset PCAP directory.")
    parser.add_argument("--output-dir", default="data/derived/pcap")
    parser.add_argument(
        "--max-packets-per-capture",
        type=int,
        help="Bounded pilot only; do not report limited-extraction results as full-dataset results.",
    )
    args = parser.parse_args(argv)
    config = load_config(args.config)
    roots = {
        "ciciot2023": args.ciciot_root,
        "edge_iiotset": args.edge_root,
    }
    output = Path(args.output_dir)
    for dataset, source_root in roots.items():
        entry = config["datasets"].get("entries", {}).get(dataset, {})
        rules = entry.get("label_rules", {})
        result = extract_dataset_pcaps(
            dataset,
            source_root,
            output / dataset,
            rules,
            args.max_packets_per_capture,
        )
        print(
            f"[pcap] {dataset}: {result['capture_count']} captures, "
            f"{result['total_packets']:,} packets written to {output / dataset}",
            flush=True,
        )
    print(f"Shared feature schema: {', '.join(FEATURE_COLUMNS)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
