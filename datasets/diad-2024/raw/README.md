# DIAD 2024 — raw files (pointer, not stored here)

The staged raw files total ~16.7 GB (Flow ~14.7 GB + Packet ~2.0 GB),
past GitHub's 1 GB free LFS quota, so they are NOT committed. This
folder holds only this README and `download-diad.sh`.

Source: CIC IoT-DIAD 2024 browse page —
https://cicresearch.ca/IOTDataset/CIC-IoT-IDAD-Dataset-2024/browse.php

## Layout (as staged on disk, 2–3 Dec 2026)

- `flow-based/attack/` — 123 Flow CSVs (DDoS/ subfolder holds the
  DDoS-ACK_Fragmentation, DDoS-HTTP_Flood- and DDoS-ICMP files)
- `flow-based/benign/` — 4 BenignTraffic Flow CSVs (base + parts 1–3)
- `packet-based/DoS/DoS-SYN_Flood/` — 8 Packet CSVs (base + parts 1–7)
- `packet-based/Mirai/Mirai-greip_flood/` — 7 Packet CSVs (base + parts
  2, 4, 6, 8, 10, 14)

Total staged: 127 Flow CSVs (27,809,999 rows) + 15 Packet CSVs
(2,599,729 rows). The full per-file list with byte sizes and row
counts is in `../processed/file_manifest.tsv` (Flow) and in
`download-diad.sh` (Flow + Packet).

## What is missing, and why

- **DoS-TCP_Flood (base + parts 1, 2, 3, 10): 5 files.** The CIC
  server returns them as ~400–560 byte stubs with no header. The
  server copies are broken; they were tried several times (browser
  rounds 3–7, 2 Dec) and are not staged. Do not re-download them.
- **Packet: 165 of 180 CSVs still missing** (all of BenignTraffic,
  BruteForce, DDoS, DoS-HTTP_Flood, DoS-TCP_Flood, DoS-UDP_Flood,
  Recon, Spoofing and Web-Based packet folders, plus Mirai-greip
  parts 1, 3, 5, 7, 9, 11–13, 15–21). Packet is NOT part of the
  processed splits and NOT required for the paper.

## How to get the raw files

The CIC site checks a registration session: a fresh session gets
"Registration required" and direct download attempts return HTTP 403.
Download in a browser after completing the CIC registration form,
from the browse page above (Flow-Based Features and Packet-Based
Features trees). Then place the files in the layout above and run
`./download-diad.sh` — it checks every file's byte size and reports
what is missing or mismatched. No download URLs are guessed in that
script; the browser route is the one that works.
