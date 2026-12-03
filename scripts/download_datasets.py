from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from flids.data import acquire_dataset
from flids.reproducibility import write_json


def main() -> int:
    parser = argparse.ArgumentParser(description="Acquire configured datasets safely.")
    parser.add_argument("--config", default="configs/research.yaml")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--path", help="Override the configured local destination.")
    parser.add_argument("--url", help="Provider-authorized direct archive URL.")
    parser.add_argument("--kaggle-slug", help="Verified Kaggle dataset identifier.")
    args = parser.parse_args()
    with Path(args.config).open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    entry = config["datasets"].get("entries", {}).get(args.dataset, {})
    destination = args.path or entry.get("path", f"data/raw/{args.dataset}")
    result = acquire_dataset(
        args.dataset,
        destination,
        direct_url=(
            args.url
            or entry.get("download_url")
            or os.getenv(f"{args.dataset.upper()}_DOWNLOAD_URL")
        ),
        kaggle_slug=args.kaggle_slug or entry.get("kaggle_slug"),
    )
    manifest_path = Path(config["project"].get("data_dir", "data")) / "metadata" / "dataset_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.is_file() else {}
    )
    manifest.setdefault("acquisitions", {})[args.dataset] = result
    write_json(manifest_path, manifest)
    print(yaml.safe_dump(result, sort_keys=False))
    return 2 if result["status"] == "manual_action_required" else 0


if __name__ == "__main__":
    raise SystemExit(main())
