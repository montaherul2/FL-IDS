# Datasets

Published copies for the FL-IDS paper: each dataset has `raw/` (as
downloaded) and `processed/` (train/val/test splits, stratified 70/10/20,
seed 42, built with the scripts in `scripts/`). DIAD 2024 is here as a
third dataset folder (Flow effectively complete; raw files are
pointers — see its README).

| Dataset | Rows (processed total) | Raw in repo | Processed |
| --- | --- | --- | --- |
| [datasense-2025](datasense-2025/README.md) | 227,191 (1sec window) | Yes — all 20 archives | train/val/test.parquet |
| [ciciot2023](ciciot2023/README.md) | 300,000 (1% mirror sample) | No — HF mirror pointer | train/val/test.parquet |
| [diad-2024](diad-2024/README.md) | 300,000 (Flow sample) | No — raw pointer (16.7 GB) | train/val/test.parquet |

## Rules that apply to every dataset here

- Split BEFORE scaling / SMOTE. Scaler is fit on train only at training
  time (`src/preprocess.py`).
- Labels harmonised to the shared 7-label taxonomy first
  (benign, dos_ddos, recon, brute_force, spoofing_mitm, malware_botnet,
  web_other). Features are NATIVE (identifiers dropped), not the
  28-feature harmonised set — that step runs at training time.
- Processed files are Parquet, not CSV: CSV would be ~1.2 GB for
  DataSense alone, past GitHub's 100 MB per-file limit and past the
  1 GB free Git LFS quota. The pipeline already reads parquet.
- Files over 50 MB use Git LFS (see `.gitattributes`). If a file cannot
  be pushed, say plainly which file and why — do not silently drop it.
- `data/raw/` and `data/processed/` at the repo root stay uncommitted
  (see `.gitignore`) — the published copies live here under `datasets/`.
