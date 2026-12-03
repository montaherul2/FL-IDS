# CIC IoT-DIAD 2024 (DIAD)

Source: Canadian Institute for Cybersecurity (UNB) —
https://cicresearch.ca/IOTDataset/CIC-IoT-IDAD-Dataset-2024/browse.php
(CIC dataset page: https://www.unb.ca/cic/datasets/iot-diad-2024.html).
Downloaded 2–3 Dec 2026 (browser downloads from the CIC browse pages,
then staged from Google Drive). DIAD re-uses the same 105 devices, 33
attacks and traffic as CICIoT2023, with a second function (device
identification) on top of anomaly detection — so it is NOT an
independent client from CICIoT2023. That overlap is disclosed, not
hidden; see the paper's design notes.

## What is staged here

Flow-Based Features: **127 of 132 CSVs, 27,809,999 rows, ~14.7 GB**.
That is effectively complete. The 5 missing files are the DoS-TCP_Flood
copies (base + parts 1, 2, 3, 10): the CIC server returns them as
~400–560 byte stubs with no header, i.e. the server copies are broken.
They were tried several times and are NOT in the splits. Do not chase
them; the loss is one attack variant's files out of 132.

Packet-Based Features: **15 of 180 CSVs, 2,599,729 rows, ~2.0 GB**
(DoS-SYN_Flood base + parts 1–7, Mirai-greip_flood base + parts 2, 4,
6, 8, 10, 14). Packet files are NOT part of the processed splits
(Flow only) and are NOT required for the paper. 165 Packet CSVs are
still missing.

Raw files are NOT in this repo (16.7 GB total, past GitHub's 1 GB free
LFS quota). `raw/` holds a README and `download-diad.sh`, which checks
every staged file's byte size. See `raw/README.md`.

## The Label column is useless — read this before using the data

Every row in every staged Flow file carries the literal value
`NeedManualLabel` in the `Label` column. The true label comes from
the FILENAME, e.g. `DoS-SYN_Flood1.pcap_Flow.csv` is DoS-SYN_Flood and
`BenignTraffic1.pcap_Flow.csv` is BenignTraffic. `label_orig` in the
splits is that filename-derived attack name. Any tool that reads the
`Label` column directly (including the `label_candidates` in
`configs/datasets.yaml`) will get garbage for this dataset.

## Staged rows by attack (Flow)

| Attack (filename) | Files | Rows |
| --- | ---: | ---: |
| DoS-SYN_Flood | 8 | 16,290,644 |
| DoS-UDP_Flood | 15 | 5,210,536 |
| DDoS-ACK_Fragmentation | 13 | 2,450,086 |
| DoS-HTTP_Flood | 2 | 1,642,744 |
| DDoS-HTTP_Flood- | 1 | 505,720 |
| VulnerabilityScan | 1 | 442,158 |
| BenignTraffic | 4 | 398,330 |
| DDoS-ICMP_Fragmentation | 20 | 320,757 |
| DDoS-ICMP_Flood | 27 | 202,251 |
| Mirai-greeth_flood | 29 | 174,588 |
| MITM-ArpSpoofing | 2 | 82,382 |
| DNS_Spoofing | 1 | 74,856 |
| SqlInjection | 1 | 6,603 |
| DictionaryBruteForce | 1 | 3,619 |
| XSS | 1 | 3,377 |
| Uploading_Attack | 1 | 1,348 |
| **Total** | **127** | **27,809,999** |

## Processed splits (Flow only)

Built with `scripts/build_diad_splits.py`: uniform ~1.19% sample per
file (seed 42, proportional to file size, so the attack distribution
is preserved) -> 330,999 working rows; clean (dropna + dedupe on the
full frame BEFORE dropping identifiers — 1,057 inf/NaN rows dropped,
0 duplicates); cap 300,000; stratified 70/10/20, seed 42; Parquet.

| Split | Rows | File |
| --- | ---: | --- |
| train | 210,000 | `processed/train.parquet` (34,488,728 B) |
| val | 30,000 | `processed/val.parquet` (5,099,904 B) |
| test | 60,000 | `processed/test.parquet` (10,198,538 B) |

Features: **76 native numeric flow features** (identifiers dropped:
Flow ID, Src IP, Src Port, Dst IP, Dst Port, Protocol, Timestamp) +
`label` (harmonised 7-label taxonomy) + `label_orig`
(filename-derived attack name). No scaling here: split before
scaling, scaler fit on train only at training time.
`processed/file_manifest.tsv` lists every staged file with its byte
size and row count.

**Imbalance warning — read this before training.** The staged data is
dominated by SYN/UDP floods, so the splits are too:

| label | train | val | test |
| --- | ---: | ---: | ---: |
| dos_ddos | 201,043 (95.7%) | 28,720 | 57,441 |
| recon | 3,359 | 480 | 959 |
| benign | 2,992 (1.4%) | 428 | 855 |
| malware_botnet | 1,313 | 187 | 375 |
| spoofing_mitm | 1,179 | 168 | 338 |
| web_other | 87 | 13 | 25 |
| brute_force | 27 | 4 | 7 |

Benign traffic is only 1.4% of the staged rows (398,330 of
27,809,999) because the benign files are small next to the SYN flood
files. This is the data as downloaded, not a sampling artefact — the
per-file proportional sample preserves it. Use class weights
(`src/preprocess.py` computes balanced weights) and report macro-F1,
not accuracy, or the flood classes will hide everything else.
