#!/usr/bin/env python3
"""Test double for scripts/run_experiments.py.

Same CLI shape (--config, --stage, --set reproducibility.seeds=[N]),
same on-disk layout (results/<name>/raw/<run_id>/ with config.yaml,
stage files, training/experiment_summary.csv), but it only sleeps
instead of training: audit 2s, prepare 2s, train 20s, evaluate 2s,
report 2s. The 20s train sleep is the kill window for the
kill/resume test — killing the guardian mid-train must not lose the
seeds that already finished.

Usage: python tests/dummy_runner.py --config tests/test-config.yaml \
    --stage all --set reproducibility.seeds=[11]
"""

import argparse
import json
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


def output_dir_of(config_path):
    text = Path(config_path).read_text(encoding="utf-8")
    try:
        import yaml

        data = yaml.safe_load(text) or {}
        return str((data.get("project") or {})["output_dir"])
    except Exception:
        match = re.search(r"output_dir:\s*(\S+)", text)
        return match.group(1).strip().strip('"').strip("'") if match else "results/test-run"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--stage", default="all")
    parser.add_argument("--set", dest="overrides", action="append", default=[])
    args = parser.parse_args()
    seed = 42
    for override in args.overrides:
        match = re.search(r"seeds=\[(\d+)\]", override)
        if match:
            seed = int(match.group(1))
    run_id = (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
              + "-" + uuid.uuid4().hex[:8])
    root = Path.cwd() / output_dir_of(args.config) / "raw" / run_id
    (root / "training").mkdir(parents=True, exist_ok=True)
    (root / "preparation").mkdir(parents=True, exist_ok=True)
    (root / "artifacts" / f"seed_{seed}").mkdir(parents=True, exist_ok=True)
    (root / "config.yaml").write_text(Path(args.config).read_text(encoding="utf-8"))
    (root / "environment.json").write_text(json.dumps({"dummy": True, "seed": seed}))
    stages = [("audit", 2), ("prepare", 2), ("train", 20), ("evaluate", 2), ("report", 2)]
    wanted = stages if args.stage == "all" else [s for s in stages if s[0] == args.stage]
    for name, seconds in wanted:
        print(f"[dummy] stage {name} (seed {seed}) ...", flush=True)
        if name == "train":
            (root / "training" / "metrics.csv").write_text(
                "experiment_name,algorithm,dataset,seed,macro_f1,attack_recall,fpr\n"
                f"centralized,centralized,ciciot2023,{seed},0.84,0.90,0.10\n"
                f"centralized,centralized,iot_diad2024,{seed},0.58,0.95,0.14\n")
        if name == "prepare":
            (root / "preparation" / f"seed_{seed}.json").write_text(
                json.dumps({"ciciot2023": {"train": 210000}, "iot_diad2024": {"train": 210000}}))
        time.sleep(seconds)
        (root / f"stage_{name}.json").write_text(json.dumps(
            {"stage": name, "status": "completed",
             "at_utc": datetime.now(timezone.utc).isoformat()}))
        print(f"[dummy] stage {name} completed", flush=True)
    if args.stage in ("all", "evaluate"):
        (root / "training" / "experiment_summary.csv").write_text(
            "experiment_name,algorithm,dataset,macro_f1_mean,macro_f1_std,"
            "attack_recall_mean,fpr_mean,seeds\n"
            f"centralized,centralized,ciciot2023,0.84,0.0,0.90,0.10,1\n"
            f"centralized,centralized,iot_diad2024,0.58,0.0,0.95,0.14,1\n")
    (root / "failed_experiments.json").write_text("[]")
    print(f"Run ID: {run_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
