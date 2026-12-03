from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from flids.config import load_config
from flids.experiments import new_run_id, run_stage
from flids.pcap import extract_dataset_pcaps


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Extract shared PCAP features, run the compatibility audit, train, "
            "evaluate, and write reports."
        )
    )
    parser.add_argument("--config", default="configs/research_pcap.yaml")
    parser.add_argument("--ciciot-root", required=True, help="Extracted CICIoT2023 PCAP directory.")
    parser.add_argument("--edge-root", required=True, help="Extracted Edge-IIoTset PCAP directory.")
    parser.add_argument("--derived-dir", default="data/derived/pcap")
    parser.add_argument("--results-dir")
    parser.add_argument("--persist-dir")
    parser.add_argument("--run-id", help="Run identifier for a new run.")
    parser.add_argument("--resume-run", help="Resume a previous run identifier.")
    args = parser.parse_args(argv)
    if args.run_id and args.resume_run:
        parser.error("Use either --run-id or --resume-run, not both.")

    config = load_config(args.config)
    roots = {
        "ciciot2023": args.ciciot_root,
        "edge_iiotset": args.edge_root,
    }
    derived_root = Path(args.derived_dir).expanduser().resolve()
    for dataset, source_root in roots.items():
        entry = config["datasets"].get("entries", {}).get(dataset, {})
        result = extract_dataset_pcaps(
            dataset,
            source_root,
            derived_root / dataset,
            entry.get("label_rules", {}),
        )
        entry["path"] = str(derived_root / dataset)
        print(
            f"[study] {dataset}: {result['capture_count']} captures, "
            f"{result['total_packets']:,} packets ready",
            flush=True,
        )

    if args.results_dir:
        config["project"]["output_dir"] = str(Path(args.results_dir).expanduser().resolve())
    if args.persist_dir:
        config["project"]["persist_dir"] = str(Path(args.persist_dir).expanduser().resolve())

    selected_run = args.resume_run or args.run_id or new_run_id()
    if args.resume_run and config["project"].get("persist_dir"):
        persisted_run = (
            Path(config["project"]["persist_dir"]) / "raw" / selected_run
        )
        local_run = (
            Path(config["project"]["output_dir"]) / "raw" / selected_run
        )
        if persisted_run.is_dir() and persisted_run.resolve() != local_run.resolve():
            shutil.copytree(persisted_run, local_run, dirs_exist_ok=True)
    print(f"[study] Run ID: {selected_run}", flush=True)
    run_stage(config, "all", selected_run)
    print(
        f"[study] Complete. Reports: "
        f"{Path(config['project']['output_dir']) / 'reports'}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
