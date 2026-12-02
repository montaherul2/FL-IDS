# DataSense / CIC-IIoT-2025

Source: CIC Research, University of New Brunswick —
https://cicresearch.ca/IOTDataset/Datasense/browse.php
(Direct download, no login/form needed.)

IIoT dataset: 40 devices, 15+ sensor types, 50 attacks, Modbus / MQTT /
CoAP / OPC UA, synchronised sensor time-series. Processed features are
windowed aggregates (1–10 sec windows).

## Raw (`raw/processed/`)

All 20 processed archives as downloaded (10 attack + 10 benign windows,
1sec–10sec) + tools + checksums. **20/20 SHA-256 verified** against the
publisher's checksum files (2 Dec 2026). Total 294,709,610 bytes.

- `attack_data/attack_samples_<N>sec.csv.tar.xz` (N = 1..10)
- `benign_data/benign_samples_<N>sec.csv.tar.xz` (N = 1..10)
- `tools/feature_selection.tar.xz`, `tools/unpack_dataset.py`

NOT downloaded (not needed): the combined
`all_attack_benign_samples.tar.xz` (3.6 GB — redundant, it is just the
20 archives merged; the server also interrupts it every time) and the
raw pcap archives.

## Processed (`processed/`) — 1sec window only

**Window choice (read this first):** the 10 windows are the SAME traffic
at different aggregation lengths, NOT 10 disjoint datasets — summing
their rows would double-count. The split below uses the **1sec window
only**: it has the most rows (227,191) and no anomaly. The 8sec attack
file has 20,820 rows where the trend says ~12,000 — do not trust that
window without checking it first. Other windows can be regenerated with
`scripts/build_datasense_splits.py` by pointing `--attack` / `--benign`
at their archives.

| Split | Rows | File |
| --- | --- | --- |
| train | 159,033 | `train.parquet` (238 MB) |
| val | 22,719 | `val.parquet` (34 MB) |
| test | 45,439 | `test.parquet` (68 MB) |

- Stratified 70/10/20, seed 42. Split before scaling; scaler fit on
  train only at training time (see `src/preprocess.py`).
- 84 native windowed-aggregate features + `label` (harmonised 7-label
  taxonomy) + `label_orig` (= `label_full`, 936 distinct values).
  Identifiers dropped: device_name, device_mac, timestamp,
  timestamp_start, timestamp_end.
- Cleaning (pipeline step 1, on the full frame before identifiers are
  dropped): 0 rows dropped — no inf/NaN rows, no full-row duplicates.
  (An earlier draft dropped 78,894 rows by deduplicating AFTER the
  identifiers were removed; that was wrong and is fixed.)
- Labels, full 1sec window (227,191 rows): benign 136,800 (60.2%),
  dos_ddos 36,476 (16.1%), recon 33,648 (14.8%), spoofing_mitm 8,062
  (3.5%), malware_botnet 7,541 (3.3%), web_other 2,796 (1.2%),
  brute_force 1,868 (0.8%).

**Why Parquet, not CSV:** the same splits as CSV would be ~1.2 GB of
text — past GitHub's 100 MB per-file limit and past the 1 GB free Git
LFS quota. Parquet compresses them to ~340 MB total, and the pipeline
already reads parquet (`pyarrow` is in `requirements.txt`).

**Why native features, not the 28-feature harmonised set:** the
pipeline's feature aliases do not match this windowed-aggregate schema,
so harmonising would zero-fill almost everything. The 28-feature
harmonisation is a training-time step (`src/preprocess.py`); these
files keep the native features so nothing is lost. Labels ARE
harmonised to the shared taxonomy.

**Seed 42 only.** Seeds 123 / 2026 from `config.yaml` can be
regenerated with the same script (`--seed`).

## Git LFS

Only three files in this dataset are tracked by LFS (see
`.gitattributes`): the 1sec attack archive (~60 MB), `train.parquet`
(~227 MB) and `test.parquet` (~65 MB). Everything else is a plain git
object.
