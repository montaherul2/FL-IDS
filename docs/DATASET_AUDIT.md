# Dataset audit and compatibility gate

## Configured sources

| Dataset | Configured path | Source / provenance | Current status |
|---|---|---|---|
| CICIoT2023 | `data/raw/ciciot2023` | [Official UNB dataset page](https://www.unb.ca/cic/datasets/iotdataset-2023.html), including its [Download the dataset link](http://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/) | Obtain the official release from the UNB page. The download portal requires registration and includes original PCAP captures. The class-directory layout supplies capture-level binary labels. Tracked processed files elsewhere in this repository are an explicitly documented unofficial mirror; do not silently treat them as the official release. |
| Edge-IIoTset | `data/raw/edge_iiotset` | [Official IEEE DataPort record](https://ieee-dataport.org/documents/edge-iiotset-new-comprehensive-realistic-cyber-security-dataset-iot-and-iiot-applications); [dataset DOI](https://doi.org/10.21227/mbc1-1h68); [original paper DOI](https://doi.org/10.1109/ACCESS.2022.3165809) | Download the PCAP captures from IEEE DataPort after signing in. The record lists a 1.48 GB ZIP, CSV and PCAP formats, CC BY 4.0 metadata, and free academic research use; verify the current record's terms when acquiring it. |
| CIC IoT-DIAD 2024 | `data/raw/iot_diad2024` | [CIC dataset page](https://www.unb.ca/cic/datasets/iot-diad-2024.html) | Optional; not enabled by default and not verified as complete in the checkout. |

Use publisher documentation to determine release, license, feature meaning,
and label semantics. Record the exact archive/file hashes and acquisition
date in the run materials. Do not commit credentials or redistribute data
without permission.

The Colab notebook does not automate publisher sign-in. Download both PCAP
releases once and keep the original archives in Drive. Extract them locally
for processing while preserving their directory structure. IEEE DataPort links
to the dataset author's Kaggle listing for updates; that listing reports
different license terms, so use it only after checking the terms for the exact
copy and record its source/version if selected. Do not silently treat a Kaggle
copy as the IEEE DataPort release.

## Audit workflow

For the legacy CSV audit, run:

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

## Shared PCAP extraction

The CICIoT2023 and Edge-IIoTset CSV schemas are not assumed to contain
semantically equivalent feature columns. The cross-dataset configuration
therefore uses `scripts/extract_pcaps.py` to derive one packet-level schema
from both raw capture sets. The extractor reads `.pcap` and `.pcapng` files
incrementally and writes one compressed CSV per capture under
`data/derived/pcap/<dataset>/`, preserving the capture grouping used for
train/validation/test splits.

Run from the repository root, preserving the publisher's directory labels:

```powershell
python scripts/run_pcap_study.py --config configs/research_pcap.yaml `
  --ciciot-root data/raw/ciciot2023/PCAP `
  --edge-root data/raw/edge_iiotset `
  --derived-dir data/derived/pcap `
  --run-id first-full-study
```

This single command extracts the data, runs the compatibility audit, and then
continues to training, evaluation, and reporting only if the audit passes.
Use `scripts/run_experiments.py --stage audit` when you explicitly want an
audit-only run.

The generated shared numeric features are: captured frame length; IPv4 total
length or IPv6 packet length; IPv4 protocol or IPv6 next-header number; TTL or
hop limit; bytes after recognized TCP/UDP/ICMP headers; within-capture packet
inter-arrival time; TCP/UDP/ICMP indicators; and the eight TCP flag bits.
Fields are derived by the same Scapy parser from both sources. Endpoint
addresses and ports are intentionally excluded. The first packet's
inter-arrival value and fields absent from a packet are blank and handled by
the training-only imputer.

Capture labels are assigned from the nearest directory matching explicit
benign/attack values in `configs/datasets.yaml`. CICIoT2023 class folders and
Edge-IIoTset normal/attack folders are supported; unrecognized or ambiguous
paths fail. This is a capture-level label applied to every packet in that
capture; verify the publisher's capture semantics before treating it as
ground truth. If any capture contains mixed benign and attack packets, this
labeling method is invalid for that capture and per-packet labels must be
obtained from a verified paired source instead. The manifest records each
capture, label directory, packet count, source metadata, schema, and whether
extraction was bounded. The research audit refuses bounded pilot output. A pilot can be made with
`--max-packets-per-capture 1000`, but its results must not be used as full
dataset results.

The extractor disables duplicate-row removal in the PCAP research config:
identical packets are repeated traffic observations, not necessarily
duplicates to discard. Extraction is streaming, but the current downstream
preparation still loads all derived rows into memory. Verify available disk
and RAM and run a small bounded pilot before committing to a full extraction.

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

For raw CSV multi-dataset runs, compare publisher feature definitions and
document semantic equivalence, units, and transformations before entering
features in `data.confirmed_shared_features`. The PCAP-derived research config
instead confirms the shared schema by applying the same documented extractor
to both sources; the audit verifies both manifests use that schema. Never use
target-test performance to select features.

## Current evidence

The prior repository audit found an unofficial processed CICIoT2023 mirror
and DataSense materials, incomplete DIAD notes, and no staged Edge-IIoTset.
No real-dataset experiments have been completed by this framework. The
synthetic smoke dataset is solely for software verification and must not be
reported as IDS performance.
