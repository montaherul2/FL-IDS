"""One-command, no-prompt Kaggle runner for the FL-IDS paper benchmark.

Run this single script on Kaggle (or anywhere) and it will:

1. check/install missing Python dependencies (never reinstalls torch if present),
2. verify the processed datasets exist and materialize Git LFS files if needed,
3. run the full per-dataset benchmark via scripts/run_paper.py,
4. write the paper assets (tables, figures, draft, manifest), and
5. zip the portable results for download (excluding huge checkpoints/prepared data).

On Kaggle it writes to /kaggle/working/flids-results and /kaggle/working/paper,
and creates /kaggle/working/flids_paper_outputs.zip.

Examples
--------
    python scripts/kaggle_run.py                 # full run, all datasets
    python scripts/kaggle_run.py --preflight     # checks only, no training
    python scripts/kaggle_run.py --quick         # 1 seed / 2 rounds validation
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import traceback
import zipfile
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASETS = ["ciciot2023", "iot_diad2024", "datasense-2025"]
REQUIRED_MODULES = {
    "joblib": "joblib",
    "matplotlib": "matplotlib",
    "numpy": "numpy",
    "pandas": "pandas",
    "psutil": "psutil",
    "pyarrow": "pyarrow",
    "yaml": "PyYAML",
    "sklearn": "scikit-learn",
    "seaborn": "seaborn",
}
EXCLUDE_DIRS = {"prepared", "checkpoints", "artifacts", "partitions", "__pycache__"}
EXCLUDE_SUFFIXES = {".npz", ".pt", ".pth", ".pkl", ".joblib", ".parquet", ".zip"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Kaggle one-command FL-IDS paper benchmark (no prompts)."
    )
    parser.add_argument(
        "--preflight", action="store_true",
        help="Check dependencies/data and exit without training.",
    )
    parser.add_argument("--quick", action="store_true")
    parser.add_argument(
        "--skip-smoke", action="store_true",
        help="Skip the synthetic cloud smoke test (it runs by default).",
    )
    parser.add_argument(
        "--smoke-only", action="store_true",
        help="Run only the synthetic smoke test, then package and exit.",
    )
    parser.add_argument("--datasets", nargs="+", default=["all"])
    parser.add_argument("--seeds", nargs="+", type=int, default=None)
    parser.add_argument("--rounds", type=int, default=None)
    parser.add_argument("--clients", type=int, default=None)
    parser.add_argument("--local-epochs", type=int, default=None)
    parser.add_argument("--centralized-epochs", type=int, default=None)
    parser.add_argument("--run-id-prefix", default="paper")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--paper-dir", default=None)
    parser.add_argument("--zip-path", default=None)
    parser.add_argument("--no-zip", action="store_true")
    return parser.parse_args()


def _on_kaggle() -> bool:
    return Path("/kaggle/working").is_dir()


def _resolve_datasets(values: list[str]) -> list[str]:
    if any(value == "all" for value in values):
        return list(DEFAULT_DATASETS)
    resolved: list[str] = []
    for value in values:
        for part in value.split(","):
            part = part.strip()
            if part and part not in resolved:
                resolved.append(part)
    unknown = [name for name in resolved if name not in DEFAULT_DATASETS]
    if unknown:
        raise SystemExit(f"Unknown dataset(s): {unknown}. Choose from {DEFAULT_DATASETS}.")
    return resolved


def _ensure_deps() -> None:
    missing = [
        (module, package) for module, package in REQUIRED_MODULES.items()
        if importlib.util.find_spec(module) is None
    ]
    if importlib.util.find_spec("torch") is None:
        missing.append(("torch", "torch"))
    if not missing:
        print("[preflight] Python dependencies present.")
        return
    print(f"[preflight] Installing missing packages: {[p for _, p in missing]}")
    for _, package in missing:
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet", package],
                check=True,
            )
        except subprocess.CalledProcessError:
            raise SystemExit(
                f"Could not install '{package}'. Enable Internet in the Kaggle "
                "notebook settings, then rerun."
            )


def _is_lfs_pointer(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            head = handle.read(200)
    except OSError:
        return False
    return head.startswith(b"version https://git-lfs")


def _split_file(base: Path, split: str) -> Path | None:
    for name in (f"{split}.parquet", f"{split}.csv"):
        candidate = base / name
        if candidate.is_file():
            return candidate
    if split == "val":
        return _split_file(base, "validation")
    return None


def _ensure_data(datasets: list[str]) -> None:
    import yaml

    spec = yaml.safe_load((PROJECT_ROOT / "configs" / "paper.yaml").read_text("utf-8"))
    entries = spec["datasets"]["entries"]
    checked: list[Path] = []
    missing: list[str] = []
    for dataset in datasets:
        entry_path = Path(entries[dataset]["path"])
        base = entry_path if entry_path.is_absolute() else PROJECT_ROOT / entry_path
        if not base.is_dir():
            missing.append(str(base))
            continue
        for split in ("train", "val", "test"):
            path = _split_file(base, split)
            if path is None:
                missing.append(str(base / f"{split}.parquet"))
            else:
                checked.append(path)
    if missing:
        raise SystemExit(
            "Missing processed dataset files:\n  " + "\n  ".join(missing)
            + "\nMake sure the repo (including datasets/) is present on Kaggle."
        )
    print(f"[preflight] Found {len(checked)} processed split files.")

    pointers = [path for path in checked if _is_lfs_pointer(path)]
    if not pointers:
        print("[preflight] Datasets are materialized (no Git LFS pointers).")
        return
    print(f"[preflight] {len(pointers)} file(s) are Git LFS pointers; fetching...")
    if not (PROJECT_ROOT / ".git").exists() or shutil.which("git") is None:
        raise SystemExit(
            "Datasets are Git LFS pointers but this copy has no .git directory. "
            "Upload the repo with the real data files, or clone it with Git LFS."
        )
    if shutil.which("git-lfs") is None and shutil.which("apt-get"):
        subprocess.run(["apt-get", "update", "-qq"], check=False)
        subprocess.run(["apt-get", "install", "-y", "-qq", "git-lfs"], check=False)
    if shutil.which("git-lfs") is None:
        raise SystemExit(
            "git-lfs is not available. Enable Internet in Kaggle (so apt-get can "
            "install it) or upload the repo with materialized data."
        )
    subprocess.run(["git", "lfs", "install", "--local"], cwd=PROJECT_ROOT, check=True)
    subprocess.run(["git", "lfs", "pull"], cwd=PROJECT_ROOT, check=True)
    still = [path for path in checked if _is_lfs_pointer(path)]
    if still:
        raise SystemExit(
            "Git LFS pull did not materialize these files:\n  "
            + "\n  ".join(str(path) for path in still)
        )
    print("[preflight] Git LFS files fetched.")


def _run_smoke(args: argparse.Namespace, output_dir: Path) -> Path:
    print("[smoke] generating synthetic data and validating the pipeline on cloud")
    subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "create_smoke_data.py")],
        cwd=PROJECT_ROOT, check=True,
    )
    smoke_root = output_dir / "smoke"
    run_id = f"{args.run_id_prefix}-smoke"
    subprocess.run(
        [
            sys.executable, str(PROJECT_ROOT / "scripts" / "run_experiments.py"),
            "--config", str(PROJECT_ROOT / "configs" / "smoke.yaml"),
            "--stage", "all",
            "--run-id", run_id,
            "--set", f"project.output_dir={smoke_root.as_posix()}",
        ],
        cwd=PROJECT_ROOT, check=True,
    )
    print(f"[smoke] completed {run_id}")
    return smoke_root


def _run_pipeline(
    args: argparse.Namespace,
    datasets: list[str],
    output_dir: Path,
    paper_dir: Path,
) -> int:
    argv = [
        "run_paper.py",
        "--config", str(PROJECT_ROOT / "configs" / "paper.yaml"),
        "--output-dir", str(output_dir),
        "--paper-dir", str(paper_dir),
        "--run-id-prefix", args.run_id_prefix,
        "--datasets", *datasets,
    ]
    if args.quick:
        argv.append("--quick")
    for flag, value in (
        ("--seeds", args.seeds),
        ("--rounds", args.rounds),
        ("--clients", args.clients),
        ("--local-epochs", args.local_epochs),
        ("--centralized-epochs", args.centralized_epochs),
    ):
        if value is None:
            continue
        argv.append(flag)
        if isinstance(value, list):
            argv.extend(str(item) for item in value)
        else:
            argv.append(str(value))

    spec = importlib.util.spec_from_file_location(
        "flids_run_paper", PROJECT_ROOT / "scripts" / "run_paper.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    saved_argv = sys.argv
    sys.argv = argv
    try:
        return int(module.main())
    except SystemExit as error:
        return int(error.code or 0)
    finally:
        sys.argv = saved_argv


def _add_tree(archive: zipfile.ZipFile, root: Path, prefix: str) -> None:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in EXCLUDE_DIRS for part in relative.parts):
            continue
        if path.suffix.lower() in EXCLUDE_SUFFIXES:
            continue
        archive.write(path, str(Path(prefix) / relative))


def _package(
    output_dir: Path,
    paper_dir: Path,
    run_ids: dict[str, str],
    zip_path: Path,
    extra_roots: list[tuple[str, Path]] | None = None,
) -> Path:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        if paper_dir.is_dir():
            _add_tree(archive, paper_dir, "paper")
        for run_id in run_ids.values():
            root = output_dir / "raw" / run_id
            if root.is_dir():
                _add_tree(archive, root, f"results/raw/{run_id}")
        for label, root in (extra_roots or []):
            if root.is_dir():
                _add_tree(archive, root, label)
    return zip_path


def main() -> int:
    os.chdir(PROJECT_ROOT)
    args = parse_args()
    datasets = _resolve_datasets(args.datasets)
    default_output = (
        Path("/kaggle/working/flids-results") if _on_kaggle()
        else PROJECT_ROOT / "results"
    )
    default_paper = (
        Path("/kaggle/working/paper") if _on_kaggle()
        else PROJECT_ROOT / "paper"
    )
    output_dir = Path(args.output_dir) if args.output_dir else default_output
    paper_dir = Path(args.paper_dir) if args.paper_dir else default_paper
    output_dir = output_dir if output_dir.is_absolute() else PROJECT_ROOT / output_dir
    paper_dir = paper_dir if paper_dir.is_absolute() else PROJECT_ROOT / paper_dir

    print("=== FL-IDS Kaggle runner ===")
    print(f"repo:       {PROJECT_ROOT}")
    print(f"datasets:   {datasets}")
    print(f"output_dir: {output_dir}")
    print(f"paper_dir:  {paper_dir}")
    if args.skip_smoke and args.smoke_only:
        raise SystemExit("--skip-smoke and --smoke-only cannot be combined.")
    _ensure_deps()
    if not args.smoke_only:
        _ensure_data(datasets)
    if args.preflight:
        print("[preflight] OK. No training run (--preflight).")
        return 0

    run_ids = {dataset: f"{args.run_id_prefix}-{dataset}" for dataset in datasets}
    started = datetime.now(timezone.utc)
    smoke_status = "disabled" if args.skip_smoke else "pending"
    smoke_root: Path | None = None
    status = 0
    if not args.skip_smoke:
        try:
            smoke_root = _run_smoke(args, output_dir)
            smoke_status = "ok"
        except BaseException:
            traceback.print_exc()
            smoke_status = "failed"
            status = 1
    if status == 0 and not args.smoke_only:
        try:
            status = _run_pipeline(args, datasets, output_dir, paper_dir)
        except BaseException:
            traceback.print_exc()
            status = 1
    if args.smoke_only:
        status = 0 if smoke_status == "ok" else 1

    result = {
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "started_at": started.isoformat(),
        "seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1),
        "status": "ok" if status == 0 else "failed",
        "datasets": datasets,
        "run_ids": run_ids,
        "smoke_status": smoke_status,
        "smoke_only": args.smoke_only,
        "output_dir": str(output_dir),
        "paper_dir": str(paper_dir),
    }
    if smoke_root is not None:
        result["smoke_root"] = str(smoke_root)

    zip_path: Path | None = None
    if not args.no_zip:
        if args.zip_path:
            zip_path = Path(args.zip_path)
        elif _on_kaggle():
            zip_path = Path("/kaggle/working/flids_paper_outputs.zip")
        else:
            zip_path = PROJECT_ROOT / "flids_paper_outputs.zip"
        extra_roots = [("results/smoke", smoke_root)] if smoke_root is not None else []
        try:
            zip_path = _package(
                output_dir, paper_dir, run_ids, zip_path, extra_roots=extra_roots
            )
            result["zip"] = str(zip_path)
            print(f"[package] {zip_path} ({zip_path.stat().st_size / 1e6:.2f} MB)")
        except Exception as error:
            result["zip_error"] = f"{type(error).__name__}: {error}"
            print(f"[package] failed: {result['zip_error']}")

    paper_dir.mkdir(parents=True, exist_ok=True)
    (paper_dir / "RUN_COMPLETE.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    summary = paper_dir / "results" / "summary_mean_std.csv"
    if summary.is_file():
        print(f"[done] summary: {summary}")
    print(f"[done] draft:   {paper_dir / 'PAPER_DRAFT.md'}")
    if zip_path is not None:
        print(f"[done] download: {zip_path}")
    print(f"[done] status:  {result['status']}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
