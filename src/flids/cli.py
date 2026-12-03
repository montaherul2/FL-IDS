from __future__ import annotations

import argparse
from typing import Any

import yaml

from flids.config import load_config
from flids.experiments import run_stage


def _parse_override(value: str) -> tuple[str, Any]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Overrides must use dotted.key=value syntax.")
    key, raw_value = value.split("=", 1)
    if not key.strip():
        raise argparse.ArgumentTypeError("Override key cannot be empty.")
    try:
        parsed = yaml.safe_load(raw_value)
    except yaml.YAMLError as error:
        raise argparse.ArgumentTypeError(str(error)) from error
    return key.strip(), parsed


def main(default_stage: str | None = None, argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run reproducible FL-IDS experiments.")
    parser.add_argument("--config", default="configs/research.yaml")
    parser.add_argument(
        "--stage", choices=("audit", "prepare", "train", "evaluate", "report", "all"),
        default=default_stage or "all",
    )
    parser.add_argument("--run-id", help="Continue a previous run directory.")
    parser.add_argument("--resume-run", help="Alias for --run-id when resuming --stage all.")
    parser.add_argument("--dry-run", action="store_true", help="Print workload estimates without training.")
    parser.add_argument(
        "--set", dest="overrides", action="append", default=[], metavar="KEY=VALUE",
        help="Override YAML settings, e.g. project.output_dir=results/try1.",
    )
    arguments = parser.parse_args(argv)
    overrides = dict(_parse_override(value) for value in arguments.overrides)
    config = load_config(arguments.config, overrides)
    selected_run = arguments.resume_run or arguments.run_id
    run_id = run_stage(config, arguments.stage, selected_run, arguments.dry_run)
    print(f"Run ID: {run_id}")
    return 0
