# Dataset audit and compatibility gate

## Configured sources

| Dataset | Configured path | Source / provenance | Current status |
|---|---|---|---|
| CICIoT2023 | `datasets/ciciot2023/processed` | [Official UNB dataset page](https://www.unb.ca/cic/datasets/iotdataset-2023.html), including its [Download the dataset link](http://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/) | Enabled. Processed splits shipped in the repo (train 210,000 / val 30,000 / test 60,000 Parquet; 46 native features + harmonized 7-class `label` + `label_orig`; seed 42; cap 300,000). They are built from the Hugging Face mirror singhsachin82736/CIC-IoT-2023-neto-full, verified at 46,686,579 rows, 50 columns, 34 Label values. The raw mirror parquet (~1.63 GB) is a pointer only (`datasets/ciciot2023/raw/download-mirror.sh`); cite the mirror as a mirror, never as the official release. Direct download of the mirror WORKS (the one verified direct URL — see `download_url` in configs/datasets.yaml, `random_3way/` train/test/validation parquet, HTTP 200 verified 3 Dec 2026). |
| CIC IoT-DIAD 2024 | `datasets/diad-2024/processed` | [CIC dataset page](https://www.unb.ca/cic/datasets/iot-diad-2024.html); browse page https://cicresearch.ca/IOTDataset/CIC-IoT-IDAD-Dataset-2024/browse.php | Enabled. Flow verified complete: 127/132 CSVs staged (27,809,999 rows); the 5 missing files are broken DoS-TCP_Flood server copies (base + parts 1/2/3/10, ~400-560 byte stubs, no header) and must never be re-downloaded. Processed splits shipped in the repo (train 210,000 / val 30,000 / test 60,000 Parquet; 76 native features + harmonized 7-class `label` + `label_orig`; seed 42; cap 300,000). WARNING: the raw CSVs' `Label` column is literally `NeedManualLabel` in every row; labels come from filenames, never from that column. Train is heavily imbalanced (dos_ddos 95.7%, benign 1.4%): report macro-F1 with class weights, never accuracy alone. Raw files (~16.7 GB) are pointers only (`datasets/diad-2024/raw/download-diad.sh`). Packet files (15/180 staged) are optional for the paper; the flow data is the main data. |
| DataSense / CIC-IIoT-2025 | `datasets/datasense-2025/processed` | [CIC DataSense browse page](https://cicresearch.ca/IOTDataset/Datasense/browse.php) | Enabled (trio member), but BLOCKED by the compatibility gate: the 3-way shared-feature intersection is EMPTY (see Current evidence below). Processed splits shipped in the repo (train 159,033 / val 22,719 / test 45,439 Parquet; 84 native features + harmonized 7-class `label` + `label_orig`; seed 42), built from the 1sec window ONLY; all 20 archives SHA-256 verified. The 10 windows (1sec-10sec) are the SAME traffic at different aggregation lengths: a split must use ONE window only, never sum windows. Its features are 1sec window aggregates with no canonical mapping yet (a window aggregate is not the same measurement as a per-flow value). Raw label columns are label1/label2/label3/label4/label_full — the raw CSVs have NO `Label` column; `label2` carries the 7 categories. |
| Edge-IIoTset | `data/raw/edge_iiotset` | [Official IEEE DataPort record](https://ieee-dataport.org/documents/edge-iiotset-new-comprehensive-realistic-cyber-security-dataset-iot-and-iiot-applications); [dataset DOI](https://doi.org/10.21227/mbc1-1h68); [original paper DOI](https://doi.org/10.1109/ACCESS.2022.3165809) | Backup / unseen-domain test ONLY, not a trio member. 2022 breaks the 2023-2026 recency rule, and Bilal et al. 2026 already used it in federated learning with CICIoT2023. Not staged in the repo. Download the CSV files from IEEE DataPort after signing in. The record lists a 1.48 GB ZIP, CC BY 4.0 metadata, and free academic research use; verify the current record's terms when acquiring it. |

Use publisher documentation to determine release, license, feature meaning,
and label semantics. Record the exact archive/file hashes and acquisition
date in the run materials. Do not commit credentials or redistribute data
without permission.

Data-source priority is (1) WEBSITE first, (2) GitHub fallback
(see `source_priority` in configs/research.yaml). The website is the
official source, but direct download from Kaggle/Colab/a VM usually
fails for the CIC browse pages (registration required; 403 on fresh
sessions), so in practice the fallback is what runs: the processed
splits shipped in this repo (`datasets/<name>/processed/`), used as-is
from a clone. The website option stays first for correctness and for
the manual route: download in your own Chrome from the CIC browse
pages, upload to the Google Drive folder 'hi', stage from Drive
(header + row count verified). The one verified direct download is
the CICIoT2023 Hugging Face mirror (see `download_url` in
configs/datasets.yaml; the CICIoT2023 raw mirror itself is a pointer
only — `datasets/ciciot2023/raw/download-mirror.sh`). For DIAD the
raw files are pointers only (`datasets/diad-2024/raw/download-diad.sh`).
`scripts/download_datasets.py` only attempts verified direct URLs and
otherwise reports `manual_action_required` with the two options; it
never claims to fetch the CIC pages directly. IEEE DataPort links to
the dataset author's Kaggle listing for updates; that listing reports
different license terms, so use it only after checking the terms for
the exact copy and record its source/version if selected. Do not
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

Verified 3 Dec 2026: CICIoT2023, DIAD 2024 and DataSense processed splits
are in the repo under `datasets/<name>/processed/` (see the table above)
and merged to main (DIAD via PR #3, commit f9533683). The framework's
loader was verified against those splits: with the fixed label rules,
all three datasets map their harmonized labels with zero unknown rows
(CICIoT2023 28 canonical features mapped, DIAD 68; DataSense 0).
Shared-feature intersection, measured from the real parquet headers
plus the fixed aliases — raw column-name intersection, all three
datasets: EMPTY (0); even pairwise raw intersections are empty
(CICIoT2023 uses short names like "flow_duration", DIAD uses
CICFlowMeter long names like "Flow Duration", DataSense uses
network_*/log_data-* aggregates). Canonical intersection, all three:
EMPTY (0). Canonical pairwise CICIoT2023 & DIAD: 6 names, 5 usable
([ack_count, fin_count, flow_duration, rst_count, syn_count] —
urg_count is constant 0 in all 300,000 DIAD processed rows, so it is
excluded). So `data.confirmed_shared_features` is EMPTY on purpose:
nothing is shared by all three datasets yet, and inventing features
is forbidden. With it empty, the compatibility gate REFUSES the
3-dataset run — honest behavior, not a bug. The 2-dataset
CICIoT2023+DIAD run works today with the 5 features above. What the
trio needs before it can train is a harmonisation decision: whether
DataSense window aggregates can be mapped onto per-flow features
(needs documented semantic review), or a different architecture. That
decision belongs to the user. No real-dataset experiments have been
completed by this framework yet. The synthetic smoke dataset is solely
for software verification and must not be reported as IDS performance.

Closest prior work: SARA-SHS (Berguiga, *Internet of Things* Vol 40,
Nov 2026, DOI 10.1016/j.iot.2026.102101) already used this exact trio in
federated learning (secure adjacent-ring aggregation, 1D-CNN, weighted
F1 98.29-99.19%). Cite it as the closest prior work; this project's
novelty is harmonisation to a common feature set plus a single MLP plus
the dataset-as-client design plus cross-dataset analysis, not "first use
of the trio". The SARA-SHS full text is paywalled; verify its feature
handling and per-dataset numbers from the full PDF (via university
email) before finalising the novelty claim.
