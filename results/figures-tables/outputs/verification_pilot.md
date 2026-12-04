# Verification — pilot (run 20261204T054309Z-27236ead)

Recomputed metrics from the per-example confusion files vs the framework's own reported numbers. Tolerance: 1e-04. Verdict: **PASS**.

| Comparison | n | Max |abs diff| | Pass |
|---|---:|---:|:---:|
| per-seed macro_f1: confusion recount vs per_dataset_metrics.csv | 48 | 5.55e-17 | yes |
| per-seed fpr: confusion recount vs per_dataset_metrics.csv | 48 | 1.11e-16 | yes |
| per-seed f1_attack: confusion recount vs per_dataset_metrics.csv | 48 | 1.11e-16 | yes |
| aggregated macro_f1 mean: recomputed vs experiment_summary.csv | 16 | 2.22e-16 | yes |
| aggregated fpr mean: recomputed vs experiment_summary.csv | 16 | 1.11e-16 | yes |
| aggregated attack_recall mean: recomputed vs experiment_summary.csv | 16 | 2.22e-16 | yes |
| aggregated macro_f1 std (sample, ddof=1): recomputed vs experiment_summary.csv | 16 | 5.29e-17 | yes |
| failed_experiments.csv row count (must be 0) | 1 | 0.00e+00 | yes |
