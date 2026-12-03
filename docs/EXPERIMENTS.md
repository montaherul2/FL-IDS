# Experiment plan

## Core comparison

The default `configs/research.yaml` defines three deterministic seeds
(`42`, `123`, `2026`), three simulated clients (one per trio dataset:
CICIoT2023, DIAD 2024 and DataSense — ONE person, ONE run), and 20 federated rounds with
two local epochs per round. NOTE: the 3-dataset run is currently
refused by the compatibility gate because the 3-way shared-feature
intersection is EMPTY (see docs/DATASET_AUDIT.md); the 2-dataset
CICIoT2023+DIAD run works today with 5 shared features. It enables centralized and independent-local
baselines, IID FedAvg, Dirichlet FedAvg, Dirichlet FedProx, and a
dataset-based partition when both datasets are available.

| Experiment | Training data | Client distribution |
|---|---|---|
| Centralized | Combined training partitions | Pooled |
| Local | One independently trained model per client | Dirichlet |
| FedAvg IID | All clients per round | IID |
| FedAvg non-IID | All clients per round | Dirichlet |
| FedProx non-IID | All clients per round | Dirichlet |
| FedAvg dataset-based | Dataset-environment clients | One dataset per client where possible |

With the default full participation, 20 × 2 local epochs matches the 40
centralized/local epochs in nominal per-example passes. This does not make
optimizer updates or convergence identical. If client fraction or epochs
change, report the resulting exposure and workload.

## Primary outcomes

Report Macro-F1, attack recall, and FPR for each dataset, algorithm,
partition, and seed. Include mean and standard deviation across seeds,
confusion matrices, and per-client test-partition metrics. Include accuracy,
precision, attack F1, FNR, specificity, balanced accuracy, MCC, ROC-AUC, and
PR-AUC as supplementary outcomes. Treat the seed as the replication unit;
client partitions within one seed are not independent experimental runs.

## Workload planning

Before full training, run `--dry-run` to inspect configured seeds, model size,
run counts, rounds, local epochs, and sample counts where available. Runtime is
not guessed; use a measured pilot on the selected runtime. Prioritize a small
number of seeds and the core FedAvg/FedProx comparisons before optional
experiments when time is limited. Do not run multiple GPU jobs concurrently
without a justified resource plan.

## Smoke experiment

`configs/smoke.yaml` uses only generated synthetic data, one seed, four
clients, two rounds, and small models. It verifies software behavior and
artifact generation. Its metrics must not be included as empirical research
results.

## Run and resume

```powershell
python scripts/run_experiments.py --config configs/research.yaml --dry-run
python scripts/run_experiments.py --config configs/research.yaml --stage all
python scripts/run_experiments.py --config configs/research.yaml --stage all --resume-run <run-id>
```

Configuration, device validation, audit, stage status, checkpoints, raw
metrics, and reports are written under `results/raw/<run-id>/`. Review
`failed_experiments.json`; failed experiments are never counted as completed
results. The report aggregates only successful run artifacts.

## Per-dataset paper benchmark (recommended)

The three processed datasets share **no** feature columns (CICIoT2023 uses
short names, DIAD uses CICFlowMeter long names, DataSense uses window
aggregates). A single model across all three is therefore not trainable from
these inputs. Instead, benchmark each dataset independently under the same
protocol using `feature_mode: native`, which trains on each dataset's own
mostly-numeric columns and drops identifiers and list-like non-numeric fields.

`configs/paper.yaml` defines this protocol: 4 clients, IID + Dirichlet (0.5),
FedAvg + FedProx, 20 rounds, 2 local epochs, 40 centralized epochs, MLP
[128, 64], seeds [42, 123, 2026]. The dataset is overridden to exactly one per
run (`<prefix>-<dataset>` run ids) because a multi-dataset run requires a
shared feature space.

```powershell
# Full paper run (writes paper/ assets; ~3-5 h on 4-CPU CPU-only machine)
python scripts/run_paper.py --config configs/paper.yaml --run-id-prefix paper

# Quick end-to-end validation on real data (1 seed, 2 rounds)
python scripts/run_paper.py --quick --run-id-prefix smoke

# Re-aggregate existing runs without retraining
python scripts/run_paper.py --no-run --run-id-prefix paper
```

Outputs under `paper/`: `results/all_metrics.csv`,
`results/summary_mean_std.csv`, `tables/main_results.{md,tex}`,
`figures/*.png`, `PAPER_DRAFT.md`, and `run_manifest.json`. The draft is an
auto-generated skeleton: complete the TODO citations/claims and review every
number before submission.

Threats to validity to keep in the paper: DIAD-2024 shares the UNB testbed and
device/attack families with CICIoT2023 (not an independent third domain); the
frozen splits are random-row, not time/session splits (temporal leakage
possible); clients are simulated on one machine; no DP/secure aggregation; no
cross-dataset model is trained.

## Kaggle: fully cloud, one command

`scripts/kaggle_run.py` is the single cloud entrypoint. It checks/installs
missing dependencies, fetches Git LFS data when needed, runs the synthetic
smoke test (`configs/smoke.yaml`), runs the full paper benchmark, then writes a
portable zip. No local training is required.

```powershell
python scripts/kaggle_run.py                 # smoke + full + package
python scripts/kaggle_run.py --smoke-only    # cloud smoke test only
python scripts/kaggle_run.py --quick         # 1 seed / short run
```

`notebooks/FL_IDS_Kaggle.ipynb` is a minimal Run All notebook that obtains the
repo (clone or uploaded Kaggle input) and calls this script. It defaults to the
pushed branch `paper/automated-benchmark`; if the repo is not pushed, attach the
repo folder as a Kaggle **input dataset** and it is copied automatically. On
Kaggle the outputs are `/kaggle/working/paper`,
`/kaggle/working/flids-results`, and `/kaggle/working/flids_paper_outputs.zip`
(large checkpoints/prepared arrays are excluded from the zip). Enable
**Internet** in the notebook sidebar for clone + LFS and use a GPU accelerator
for speed.

**Do not use Google Drive on Kaggle.** Kaggle kernels cannot mount Google Drive
(`from google.colab import drive` raises `NotImplementedError`). The data comes
from the cloned repo / Git LFS or from a Kaggle input dataset, never Drive.
