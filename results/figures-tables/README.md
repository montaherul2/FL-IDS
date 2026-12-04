# Step 6 — Figures and tables pipeline (FL-IDS paper)

Builds every results table and figure for the paper **from the real run
files only** — per-example confusion CSVs, `per_dataset_metrics.csv`,
`training_history.csv`, `experiment_summary.csv`. No number is ever
hand-written or guessed. Accuracy is never used anywhere.

## Scripts

| File | What it does |
|---|---|
| `flids_common.py` | Shared loaders. Finds the run-id dir under `raw/`, recounts all 48 (pilot) / 72 (trio) confusion files into TP/FP/TN/FN, computes macro-F1, per-class F1, FPR, attack recall and predicted-attack share per (experiment, dataset, seed), aggregates mean ± sample std (ddof=1) across seeds, extracts pooled-validation series from `training_history.csv`, and verifies the recount against the framework's own reported numbers. |
| `build_tables.py` | Writes the test tables (CSV + Markdown + booktabs LaTeX), the per-seed table, the pooled-validation series table, the pilot-vs-trio delta table (both runs only), and the verification report (JSON + Markdown). |
| `build_figures.py` | Matplotlib figures, all PNG at 300 dpi: (a) pooled-validation macro-F1 curves per round (mean ± 1 std band), (b) grouped test macro-F1 bars per experiment per dataset (pilot vs trio side by side when both runs exist; ✕ marks cells with FPR > 0.95), (c) collapse-evidence figure (predicted-attack share + FPR per cell). |
| `run_all.py` | The one-command runner. Builds everything for both runs + delta table. |
| `run_all.sh` | Shell shortcut for `run_all.py` with defaults (uses the FL-IDS venv). |

## Inputs

A run directory is the **extracted** results directory of one run:

- pilot: `~/workspace/flids-audit/pilot-results/3seed/extracted`
- trio: `~/workspace/flids-audit/trio-results/3seed/extracted`

Expected layout inside each (auto-detected run-id subdir under `raw/`):

```
tables/experiment_summary.csv
raw/<RUN_ID>/training/per_dataset_metrics.csv
raw/<RUN_ID>/training/training_history.csv
raw/<RUN_ID>/confusion/<experiment>[_<dataset>]_seed<seed>.csv
raw/failed_experiments.csv
```

Note the two confusion filename patterns: most files are
`<experiment>_<dataset>_seed<seed>.csv`, but cross files are
`<experiment>_seed<seed>.csv` (the target dataset is already inside the
experiment name, e.g. `cross_ciciot2023_to_iot_diad2024_seed42.csv`).
Resolution is driven by `per_dataset_metrics.csv`, never guessed from
the filename alone.

## How to run

When Run 2 (trio 3-seed) lands, extract its results zip into
`~/workspace/flids-audit/trio-results/3seed/extracted` (same layout as the
pilot 3-seed extraction) and run **one command**:

```bash
cd ~/workspace/flids-audit/figures-tables && ./run_all.sh
```

That regenerates everything: pilot tables/figures, trio tables/figures,
the pilot-vs-trio delta table, and the combined pilot-vs-trio bar chart.
If the trio directory is missing, the runner builds pilot-only output
and says so clearly.

Individual pieces:

```bash
# tables only (pilot + trio)
/home/hatch/workspace/.venvs/fl-ids-env/bin/python build_tables.py \
  --pilot ~/workspace/flids-audit/pilot-results/3seed/extracted \
  --trio  ~/workspace/flids-audit/trio-results/3seed/extracted \
  --out   outputs

# figures only (same arguments)
/home/hatch/workspace/.venvs/fl-ids-env/bin/python build_figures.py \
  --pilot ~/workspace/flids-audit/pilot-results/3seed/extracted \
  --trio  ~/workspace/flids-audit/trio-results/3seed/extracted \
  --out   outputs
```

## Outputs (`outputs/`)

- `table_test_3seed_<run>.csv` / `.md` / `.tex` — mean ± std across 3
  seeds per (experiment, dataset): macro-F1, F1 attack, F1 benign, FPR,
  attack recall, predicted-attack share, test n.
- `table_test_per_seed_<run>.csv` — recomputed metrics per seed.
- `table_val_series_<run>.csv` — pooled-validation macro-F1 per round
  (mean ± std across seeds). **Pooled validation hides per-dataset
  collapse** — stated on the figure and in the tables; never present it
  as per-dataset validation.
- `table_delta_pilot_vs_trio.csv` / `.md` — trio − pilot deltas (both
  runs only).
- `fig_val_curves_<run>.png`, `fig_test_bars_<run>.png`,
  `fig_test_bars_pilot_vs_trio.png`, `fig_collapse_<run>.png`.
- `verification_<run>.json` / `.md` — recount-vs-framework agreement.
- `RUN_LOG.md` — what ran, when, with which inputs.

## Verification (pilot 3-seed, run 20261204T054309Z-27236ead)

Recomputed-from-confusion vs framework-reported: **all 8 checks PASS**,
max |diff| ≈ 1e-16 (floating-point noise), tolerance 1e-4. This covers
per-seed macro-F1, FPR and F1-attack (48 cells each), aggregated
macro-F1/FPR/attack-recall means (16 cells each), macro-F1 std, and
`failed_experiments.csv` empty. The framework's std is the sample std
(ddof=1) — confirmed, not assumed.

Spot-check against the previously verified numbers (all match):

| Experiment | CICIoT2023 | DIAD 2024 |
|---|---|---|
| Centralized | 0.8416 ± 0.0026 | 0.5781 ± 0.0028 |
| FedAvg IID | 0.8451 ± 0.0021 | 0.5720 ± 0.0013 |
| FedAvg non-IID | 0.8429 ± 0.0008 | 0.5693 ± 0.0091 |
| FedProx non-IID | 0.8434 ± 0.0022 | 0.5636 ± 0.0086 |
| FedAvg dataset-based | 0.5041 ± 0.0163 | 0.5240 ± 0.0034 |
| Cross | 0.4937 ± 0.0001 (DIAD→CICIoT) | 0.4964 ± 0.0000 (CICIoT→DIAD) |

Collapse confirmed again in the 3-seed recount: both cross cells have
F1 benign = 0.0000, FPR = 1.0000, predicted-attack share = 1.0000
(predict attack for every test example). Centralized DIAD shows the
macro-F1 trap plainly: macro-F1 0.5781 while F1 benign is only 0.2068 —
every table therefore carries FPR + per-class F1 next to macro-F1.

## Bar-chart abbreviations

FA = FedAvg, FP = FedProx, DB = dataset-based, LC = local client,
C = CICIoT2023, D = DIAD 2024, S = DataSense 2025. Full names are in
the tables.

## Still pending

- **Run 2 (trio 3-seed) data** — training on Kaggle, expected
  ~6:30–6:45 AM MST 4 Dec. When it lands: extract to
  `~/workspace/flids-audit/trio-results/3seed/extracted` and run
  `./run_all.sh`. The two-run path was already dry-tested end to end
  (with a copy of the pilot data as a stand-in trio: delta table,
  combined bar chart, both verifications all worked; the stand-in was
  deleted afterwards and is not in `outputs/`).
- Nothing is pushed to GitHub from here — the parent handles uploads.
