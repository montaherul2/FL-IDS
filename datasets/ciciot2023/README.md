# CICIoT2023

Source: CIC Research, University of New Brunswick —
https://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/browse.php
(105 IoT devices, 33 attacks in 7 categories, 46 features.)

## Raw (`raw/`) — HF mirror, not in the repo

The official merged CSVs (Merged01–Merged63) were tried twice (2 Dec
2026) and stalled at 0/63 both times — the CIC server is too slow for
them. The raw data used here is the Hugging Face mirror
**singhsachin82736/CIC-IoT-2023-neto-full**
(https://huggingface.co/datasets/singhsachin82736/CIC-IoT-2023-neto-full),
`random_3way` config. The mirror is UNOFFICIAL — cite it as a mirror in
the paper, never as the official CIC download.

The mirror's three parquet files total ~1.63 GB, past GitHub's 1 GB
free Git LFS quota (the train file alone is 1.30 GB), so they are NOT
in this repo. Fetch them with the script in `raw/`:

```bash
bash raw/download-mirror.sh
```

| File | Bytes | Rows |
| --- | --- | --- |
| random_3way/train-00000-of-00001.parquet | 1,302,263,473 | 37,349,263 |
| random_3way/test-00000-of-00001.parquet | 162,741,382 | 4,668,657 |
| random_3way/validation-00000-of-00001.parquet | 162,773,722 | 4,668,659 |
| **Total** | **~1.63 GB** | **46,686,579** |

Verified 2 Dec 2026: 46,686,579 rows total (exactly Neto et al. 2023),
50 columns = 46 features + Label / Label_orig / attack_class / label,
34 distinct `Label` values, and the 8 `attack_class` totals match the
mirror's README exactly (DDoS 33,984,560; DoS 8,090,738; Mirai 2,634,124;
Benign 1,098,195; Spoofing 486,504; Recon 354,565; Web-based 24,829;
BruteForce 13,064). Mirror splits are stratified 80/10/10 on the binary
label, seed 42. NaN/Inf rows are kept in the mirror (no dropna). The
official `README.pdf` is kept in `raw/` for reference.

## Processed (`processed/`)

The mirror's own 80/10/10 splits are NOT used — the paper plan uses
stratified 70/10/20 with a 300k training-row cap, so the splits are
rebuilt here from the full 46,686,579 rows (see
`scripts/build_ciciot2023_splits.py`).

| Split | Rows | File |
| --- | --- | --- |
| train | 210,000 | `train.parquet` (9.5 MB) |
| val | 30,000 | `val.parquet` (1.4 MB) |
| test | 60,000 | `test.parquet` (2.8 MB) |

- Sampling: uniform 1% per 1M-row batch (seed 42) → 466,864-row
  working set. Per-batch uniform sampling stays representative even if
  a file is ordered by attack type.
- Cleaning (pipeline step 1, on the full frame): 0 inf/NaN rows
  dropped; 27,640 full-row duplicates dropped (466,864 → 439,224).
  The mirror keeps NaN/Inf rows, but none appeared in the 1% sample.
- Cap: 300,000 rows (config.yaml `cap_per_dataset`), then stratified
  70/10/20, seed 42. Split before scaling; scaler fit on train only.
- 46 native mirror features + `label` (harmonised 7-label taxonomy) +
  `label_orig` (= `Label`, 34 values).
- Labels, train split (210,000 rows): dos_ddos 188,128 (89.6%),
  malware_botnet 12,414 (5.9%), benign 5,188 (2.5%), spoofing_mitm
  2,378 (1.1%), recon 1,726 (0.8%), web_other 104, brute_force 62.
  **The dataset is heavily DDoS-dominated** — that is the mirror's
  reality (DDoS is 33.98M of 46.69M rows), not a sampling artefact.
  The pipeline's balanced class weights handle this at training time.

**Why Parquet, not CSV:** the pipeline already reads parquet
(`pyarrow` in `requirements.txt`), and CSV would be far larger than
GitHub allows as a plain file (100 MB limit).

**Why native features, not the 28-feature harmonised set:** that
mapping zero-fills ~15 of 28 features for this dataset (no ports, no
fwd/bwd packet/byte columns in the mirror) and drops the statistical
features. The 28-feature harmonisation is a training-time step
(`src/preprocess.py`); these files keep the native features so nothing
is lost. Labels ARE harmonised to the shared taxonomy.

**Seed 42 only.** Seeds 123 / 2026 from `config.yaml` can be
regenerated with the same script (`--seed`).
