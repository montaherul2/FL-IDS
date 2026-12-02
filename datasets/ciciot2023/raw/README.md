# CICIoT2023 — raw data

Source: Hugging Face mirror **singhsachin82736/CIC-IoT-2023-neto-full**
(https://huggingface.co/datasets/singhsachin82736/CIC-IoT-2023-neto-full),
`random_3way` config. The mirror is UNOFFICIAL — cite it as a mirror in
the paper, never as the official CIC download.

## Why the parquet files are not in this repo

The mirror's three parquet files total ~1.63 GB. GitHub's free Git LFS
quota is 1 GB, so they cannot be pushed here (the train file alone is
1.30 GB). The files are public and permanent on Hugging Face, so this
folder holds a download script instead of the files themselves. Run it
to fetch them:

```bash
bash download-mirror.sh
```

## Files (as downloaded 2 Dec 2026, verified)

| File | Bytes | Rows |
| --- | --- | --- |
| random_3way/train-00000-of-00001.parquet | 1,302,263,473 | 37,349,263 |
| random_3way/test-00000-of-00001.parquet | 162,741,382 | 4,668,657 |
| random_3way/validation-00000-of-00001.parquet | 162,773,722 | 4,668,659 |
| **Total** | **~1.63 GB** | **46,686,579** |

Verified 2 Dec 2026: total rows 46,686,579 (exactly Neto et al. 2023),
50 columns = 46 features + Label / Label_orig / attack_class / label,
34 distinct `Label` values, and the 8 `attack_class` totals match the
mirror's README exactly (DDoS 33,984,560; DoS 8,090,738; Mirai 2,634,124;
Benign 1,098,195; Spoofing 486,504; Recon 354,565; Web-based 24,829;
BruteForce 13,064). Splits are stratified 80/10/10 on the binary label,
seed 42. NaN/Inf rows are kept in the mirror (no dropna).

## Official source (not used — server stalls)

The official merged CSVs (Merged01–Merged63) were tried twice from
https://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/browse.php and
stalled at 0/63 both times. The mirror was chosen instead (2 Dec 2026).
The official README.pdf is kept in `raw/` alongside this file for
reference.
