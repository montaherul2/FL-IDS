# Dataset audit and compatibility gate

## Configured sources

| Dataset | Configured path | Source / provenance | Current status |
|---|---|---|---|
| CICIoT2023 | `data/raw/ciciot2023` | [Official UNB dataset page](https://www.unb.ca/cic/datasets/iotdataset-2023.html), including its [Download the dataset link](http://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/) | Obtain the official release from the UNB page. The download portal requires registration. Prefer the CSV flow-feature directory for this project; PCAPs are not required. Tracked processed files elsewhere in this repository are an explicitly documented unofficial mirror; do not silently treat them as the official release. |
| Edge-IIoTset | `data/raw/edge_iiotset` | [Official IEEE DataPort record](https://ieee-dataport.org/documents/edge-iiotset-new-comprehensive-realistic-cyber-security-dataset-iot-and-iiot-applications); [dataset DOI](https://doi.org/10.21227/mbc1-1h68); [original paper DOI](https://doi.org/10.1109/ACCESS.2022.3165809) | Download the CSV files from IEEE DataPort after signing in. The record lists a 1.48 GB ZIP, CC BY 4.0 metadata, and free academic research use; verify the current record's terms when acquiring it. |
| CIC IoT-DIAD 2024 | `data/raw/iot_diad2024` | [CIC dataset page](https://www.unb.ca/cic/datasets/iot-diad-2024.html) | Optional; not enabled by default and not verified as complete in the checkout. |

Use publisher documentation to determine release, license, feature meaning,
and label semantics. Record the exact archive/file hashes and acquisition
date in the run materials. Do not commit credentials or redistribute data
without permission.

The Colab notebook stages official files from Drive but does not automate
publisher sign-in. Download CICIoT2023 from the UNB page and Edge-IIoTset from
IEEE DataPort once, then keep the extracted CSV files in Drive for subsequent
runs. IEEE DataPort links to the dataset author's Kaggle listing for updates;
that listing reports different license terms, so use it only after checking
the terms for the exact copy and record its source/version if selected. Do not
silently treat a Kaggle copy as the IEEE DataPort release.

## Audit workflow

Run:

```powershell
python scripts/inspect_datasets.py --config configs/research.yaml
python scripts/run_experiments.py --config configs/research.yaml --stage audit
```

The default research audit reads at most 1,000 rows per file to validate
schemas, label handling, and candidate feature overlap. It reports sampled
class counts rather than full-dataset counts. Exact duplicate-row hashing and
full-file SHA-256 hashing are disabled by default; both require reading the
entire input and can take substantial time. Enable
`data.audit_sample_rows_per_file: null` for a full row scan,
`data.audit_exact_duplicate_check: true` for exact row hashes, or
`data.audit_file_sha256: true` for file hashes only when needed. The audit does
not prove that matching feature names have matching units, definitions, or
measurement procedures. It prints per-file completion messages and a flushed
one-second heartbeat while processing a file.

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

The CICIoT2023 CSV release staged for this study stores class names in the
parent directories rather than in a label column. With
`label_from_parent_directory` enabled for CICIoT2023, the loader records the
parent directory as the source label: `Benign_Final` maps to benign, and the
explicitly configured attack-class directories map to attack. The audit
reports these original class names. Unknown directory labels remain unknown
and fail during preparation; do not infer that arbitrary folders are attacks.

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
