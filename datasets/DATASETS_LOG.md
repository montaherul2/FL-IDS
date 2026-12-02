# DATASETS_LOG.md

Download and staging log for the FL-IDS datasets. Dates are 2026-12-02
(Asia/Dhaka) unless noted.

## DataSense / CIC-IIoT-2025 — COMPLETE (processed set)

- Source: https://cicresearch.ca/IOTDataset/Datasense/browse.php (direct
  download, no login/form).
- 20/20 processed archives SHA-256 verified (10 attack + 10 benign,
  1sec–10sec), 294,709,610 bytes total, + feature_selection.tar.xz +
  unpack_dataset.py. Staged at `datasets/datasense-2025/raw/processed/`.
- NOT downloaded: combined all_attack_benign_samples.tar.xz (3.6 GB,
  redundant — it is the 20 archives merged; server interrupts it every
  time) and raw pcap archives.
- Windows finding: the 10 windows are the SAME traffic at different
  aggregation lengths — split uses ONE window only (1sec, 227,191 rows).
  8sec attack file is anomalous (20,820 rows vs ~12,000 expected).
- Processed splits (1sec, seed 42, stratified 70/10/20): train 159,033 /
  val 22,719 / test 45,439. Cleaning dropped 0 rows. 84 native features
  + harmonised label + label_orig. Parquet (see README for why).
- Build script: `scripts/build_datasense_splits.py`.

## CICIoT2023 — COMPLETE (via HF mirror)

- Official merged CSVs (Merged01–Merged63) tried twice from
  https://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/browse.php —
  0/63 both times (server stalls).
- Mirror used: singhsachin82736/CIC-IoT-2023-neto-full (random_3way),
  downloaded 2 Dec 2026, byte-exact vs HF API. Verified: 46,686,579
  rows, 50 cols, 34 Label values, attack_class totals match the mirror
  README exactly. Mirror parquet files (~1.63 GB) are NOT in the repo
  (past the 1 GB free LFS quota) — `datasets/ciciot2023/raw/` holds a
  download script + verification instead.
- Processed splits (1% uniform sample per 1M-row batch, seed 42 →
  466,864 rows; dedupe dropped 27,640; cap 300,000; stratified 70/10/20):
  train 210,000 / val 30,000 / test 60,000. 46 native features +
  harmonised label + label_orig. Parquet.
- Build script: `scripts/build_ciciot2023_splits.py`.

## CIC IoT-DIAD 2024 — IN PROGRESS (41/132 flow CSVs)

- Source: https://cicresearch.ca/IOTDataset/CIC-IoT-IDAD-Dataset-2024/browse.php
  (direct download, no login/form). No publisher.sha256 exists for DIAD;
  staged files are size/header-checked only.
- 41 flow CSVs staged (690,386 rows) in workspace staging; ~91 missing.
  10 base files failed twice (BenignTraffic, DDoS-HTTP_Flood-,
  VulnerabilityScan, MITM-ArpSpoofing, DoS-HTTP_Flood, DoS-HTTP_Flood1,
  DDoS-ACK_Fragmentation, DDoS-ACK_Fragmentation1, DoS-SYN_Flood,
  DoS-UDP_Flood). Packet tree (180 CSVs) not downloaded; a packet-level
  parquet mirror (180 files, 133 MB) is on disk as fallback.
- NOT pushed with this batch. Will be added as `datasets/diad-2024/`
  once its download completes, with processed splits built the same way.
