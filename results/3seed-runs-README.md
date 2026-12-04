# FL-IDS 3-seed runs — results, notebooks, figures and tables

Everything from the two full 3-seed runs (Step 5 of the research plan),
plus the figures-and-tables pipeline that was built from them (Step 6).
All numbers below are mean ± sample std across seeds 42, 123, 2026,
recomputed from the per-example confusion files in the zips.
Judge by macro-F1, never accuracy — the test sets are ~98% attack on
CICIoT2023/DIAD, so accuracy would hide the collapse. Every table in
`figures-tables/outputs/` carries FPR + per-class F1 next to macro-F1.

## The two runs

| | Run 1 — pilot (2 datasets) | Run 2 — trio (3 datasets) |
|---|---|---|
| Run ID | 20261204T054309Z-27236ead | 20261204T100615Z-07f65afa |
| Datasets | CICIoT2023 + DIAD 2024 | CICIoT2023 + DIAD 2024 + DataSense 2025 |
| Seeds | 42, 123, 2026 | 42, 123, 2026 |
| Train time | 2h 56m 29s (Kaggle T4) | 3h 24m 38s (Kaggle T4) |
| failed_experiments | EMPTY | EMPTY |
| Kaggle notebook | Version #2 (Quick Save) | Version #2 (Quick Save) |

## Headline test macro-F1 (mean ± std, 3 seeds)

Centralized:
- Pilot — CICIoT2023 0.8416 ± 0.0026, DIAD 0.5781 ± 0.0028
- Trio — CICIoT2023 0.8593 ± 0.0014, DataSense 0.7215 ± 0.0325, DIAD 0.6028 ± 0.0040

FedAvg IID:
- Pilot — CICIoT2023 0.8451 ± 0.0021, DIAD 0.5720 ± 0.0013
- Trio — CICIoT2023 0.8624 ± 0.0016, DataSense 0.6718 ± 0.0014, DIAD 0.6019 ± 0.0012

FedAvg dataset-based (one dataset = one client):
- Pilot — CICIoT2023 0.5041 ± 0.0163, DIAD 0.5240 ± 0.0034
- Trio — CICIoT2023 0.2318 ± 0.0289, DataSense 0.4173 ± 0.1400, DIAD 0.5081 ± 0.0040
- Dataset-as-client is worse in the trio than in the 2-dataset control
  (CICIoT2023 0.5041 → 0.2318).

Cross-dataset — collapsed in every direction (predicts attack for
(nearly) every test example; F1 benign 0.0000, FPR 1.0000):
- Pilot — CICIoT2023→DIAD 0.4964 ± 0.0000, DIAD→CICIoT2023 0.4937 ± 0.0001
- Trio — CICIoT2023→DIAD 0.4964 ± 0.0000, DIAD→CICIoT2023 0.4937 ± 0.0000,
  CICIoT2023→DataSense 0.3534 ± 0.0000, DIAD→DataSense 0.3481 ± 0.0039,
  DataSense→CICIoT2023 0.0185 ± 0.0053 (the mirror image: predicts benign
  for 96.4%), DataSense→DIAD 0.1658 ± 0.1842

## What is in each folder

- `results/pilot-3seed/` — Run 1 outputs as downloaded from Kaggle:
  `results.zip` (20,614,389 B, 297 entries), the executed notebook
  `notebook-3seed.ipynb`, and `federated-patch.diff` (the one-line
  convergence fix from PR #14, applied in-session because the PR was
  unmerged at run time).
- `results/trio-3seed/` — Run 2 outputs: `results.zip` (23,815,892 B),
  `notebook-3seed.ipynb`, `federated-patch.diff` (same patch).
- `results/figures-tables/` — the Step 6 pipeline and its outputs:
  `flids_common.py`, `build_tables.py`, `build_figures.py`,
  `run_all.py` + `run_all.sh`, `README.md`, and `outputs/` (6 PNG
  figures at 300 dpi, test/per-seed/val-series tables in CSV + Markdown
  + LaTeX, the pilot-vs-trio delta table, verification reports, RUN_LOG).
  To re-run: extract both `results.zip` files, then
  `cd results/figures-tables && ./run_all.sh --pilot <pilot extracted dir>
  --trio <trio extracted dir>` (defaults are the sandbox paths
  `~/workspace/flids-audit/pilot-results/3seed/extracted` and
  `~/workspace/flids-audit/trio-results/3seed/extracted`).

## How the numbers were verified

Every macro-F1, FPR and per-class F1 in the tables was recomputed from
the per-example confusion files inside the zips and checked against the
framework's own `experiment_summary.csv` — all checks pass, max
difference ~1e-16. See `figures-tables/outputs/verification_pilot.md`
and `verification_trio.md`.
