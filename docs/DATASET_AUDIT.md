# Dataset audit and compatibility gate

## Configured sources

| Dataset | Configured path | Source / provenance | Current status |
|---|---|---|---|
| CICIoT2023 | `data/raw/ciciot2023` | [CIC dataset page](https://www.unb.ca/cic/datasets/iotdataset-2023.html) | Must be supplied and audited. Tracked processed files elsewhere in this repository are an explicitly documented unofficial mirror; do not silently treat them as the official release. |
| Edge-IIoTset | `data/raw/edge_iiotset` | [Dataset paper DOI](https://doi.org/10.1109/ACCESS.2022.3165809) | Must be supplied from an authorized release. The DOI is a citation, not a direct download URL. |
| CIC IoT-DIAD 2024 | `data/raw/iot_diad2024` | [CIC dataset page](https://www.unb.ca/cic/datasets/iot-diad-2024.html) | Optional; not enabled by default and not verified as complete in the checkout. |

Use publisher documentation to determine release, license, feature meaning,
and label semantics. Record the exact archive/file hashes and acquisition
date in the run materials. Do not commit credentials or redistribute data
without permission.

## Audit workflow

Run:

```powershell
python scripts/inspect_datasets.py --config configs/research.yaml
python scripts/run_experiments.py --config configs/research.yaml --stage audit
```

The audit profiles supported CSV/Parquet inputs by chunks, recording input
fingerprints, row counts, label distributions, missing/infinite/constant
fields, duplicates, and candidate feature overlap. It does not prove that
matching names have matching units, definitions, or measurement procedures.

Check `results/reports/dataset_profile.md`,
`results/raw/<run-id>/dataset_audit.json`, and
`data/metadata/dataset_manifest.json`. Resolve any missing dataset, unknown
label, empty feature, or compatibility failure before training.

## Label mapping review

Review the dataset-specific rules in `configs/datasets.yaml`. The pipeline
uses `0 = benign` and `1 = attack`; unknown labels fail under the default
`unknown_label_policy: error`. Do not change the policy to `drop` to conceal
unmapped classes. If release labels differ, explicitly update the rules and
add a test for the observed labels before running experiments.

## Shared feature review

For a multi-dataset run, compare the publisher's feature definitions and
document semantic equivalence, units, and any transformations. Then enter
only confirmed canonical feature names in
`data.confirmed_shared_features` in `configs/research.yaml`. The runner checks
that these features exist with consistent numeric/categorical types, but
cannot determine semantic equivalence automatically. Never use target-test
performance to select shared features.

## Current evidence

The prior repository audit found an unofficial processed CICIoT2023 mirror
and DataSense materials, incomplete DIAD notes, and no staged Edge-IIoTset.
No real-dataset experiments have been completed by this framework. The
synthetic smoke dataset is solely for software verification and must not be
reported as IDS performance.
