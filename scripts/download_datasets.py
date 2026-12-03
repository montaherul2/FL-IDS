"""Acquire a configured dataset, or explain honestly why it cannot be fetched.

Data-source priority (see configs/research.yaml `source_priority`):
  1. website — the official source. Only URLs that are VERIFIED directly
     downloadable are attempted here (currently only the CICIoT2023
     Hugging Face mirror, via `download_url` in configs/datasets.yaml).
     The CIC browse pages are NOT fetched directly: they require
     registration and return 403 on fresh sessions / direct requests.
     For those, this script reports `manual_action_required` with the
     working manual route instead of pretending a download happened.
  2. github_splits — the processed splits already in this repo
     (each research.yaml entry's `path`). This is the default that
     actually runs; no download is needed when running from a clone.
"""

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
    # `download_url` lives in the dataset spec (configs/datasets.yaml),
    # the single source of truth; the research config only carries paths.
    spec_entry: dict = {}
    spec_name = config["datasets"].get("spec_file")
    if spec_name:
        spec_path = Path(args.config).parent / spec_name
        if spec_path.is_file():
            with spec_path.open("r", encoding="utf-8") as handle:
                spec_entry = (yaml.safe_load(handle) or {}).get("datasets", {}).get(args.dataset, {})
    direct_url = (
        args.url
        or entry.get("download_url")
        or spec_entry.get("download_url")
        or os.getenv(f"{args.dataset.upper()}_DOWNLOAD_URL")
    )
    destination = args.path or entry.get("path", f"data/raw/{args.dataset}")
    if direct_url and not args.path and destination.endswith("processed"):
        # Raw files belong in raw/, never mixed into the processed splits.
        destination = str(Path(destination).parent / "raw")
    result = acquire_dataset(
        args.dataset,
        destination,
        direct_url=direct_url,
        kaggle_slug=args.kaggle_slug or entry.get("kaggle_slug"),
    )
    if result["status"] == "manual_action_required":
        # No verified direct download exists for this dataset. Say so,
        # and point at the two real options in priority order instead of
        # leaving the user with a bare "provide a URL".
        website = entry.get("source") or spec_entry.get("source")
        github_fallback = entry.get("path")
        result["website"] = website
        result["github_fallback"] = github_fallback
        result["message"] = (
            "No verified direct download for this dataset: the official "
            "website cannot be fetched directly (CIC browse pages require "
            "registration and return 403 on fresh sessions). Options in "
            "priority order: (1) website — download in your own Chrome "
            f"from {website}, upload to the Google Drive folder 'hi', "
            "stage from Drive (header + row count verified); "
            f"(2) GitHub fallback — use the processed splits already in "
            f"the repo at {github_fallback} (no download needed when "
            "running from a repo clone)."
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
