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
