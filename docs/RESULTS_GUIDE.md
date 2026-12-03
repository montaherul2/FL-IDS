# Results and artifacts guide

The default root is `results/`; change it with `project.output_dir`. Each
execution receives a run ID and stores the following:

```text
results/
├── raw/
│   └── <run-id>/
│       ├── config.yaml
│       ├── environment.json
│       ├── dataset_audit.json
│       ├── stage_*.json
│       ├── checkpoints/
│       ├── training/
│       │   ├── metrics.csv
│       │   ├── training_history.csv
│       │   ├── per_dataset_metrics.csv
│       │   ├── per_client_metrics.csv
│       │   └── communication_cost.csv
│       ├── confusion/
│       └── figures/
├── aggregated/
├── tables/
├── figures/
└── reports/
    └── FINAL_EXPERIMENT_REPORT.md
```

The exact files depend on enabled stages and completed experiments. Raw
per-run rows are the source of truth; inspect them before using aggregates.
Failures are recorded under `failed_experiments.json` and
`raw/failed_experiments.csv`.

## Primary files to inspect

- `raw/<run-id>/config.yaml`: effective experiment settings.
- `raw/<run-id>/environment.json` and `device_validation.json`: software,
  hardware, device, and validation information.
- `raw/<run-id>/dataset_audit.json`: data profiles and compatibility status.
- `raw/<run-id>/training/metrics.csv`: held-out test results by experiment
  and dataset.
- `raw/<run-id>/training/per_client_metrics.csv`: client-partition results.
- `raw/<run-id>/training/training_history.csv`: per-round validation and
  resource records.
- `raw/<run-id>/training/communication_cost.csv`: estimated model-state
  communication.
- `tables/experiment_summary.csv` and `aggregated/`: descriptive aggregates.
- `figures/<run-id>/`: comparison, convergence, client distribution, and
  confusion-matrix plots.
- `reports/FINAL_EXPERIMENT_REPORT.md`: generated run summary and limitations.

## Interpretation

Use the held-out test rows for final reporting; validation rows are for
federated round selection/monitoring. Report mean and standard deviation over
the configured seeds, per-dataset variation, attack recall, FPR, and
client-level variability. Do not select only the best seed or client.
Communication is a model-size estimate, not measured network traffic. An
empty or missing metric can indicate that it is undefined for the data, not
that it is zero.

The generated report is descriptive, not a statistical significance analysis.
Plan the inferential method separately, account for the small number of
seeds, and do not claim a result until the full real-data run and provenance
checks have succeeded.
