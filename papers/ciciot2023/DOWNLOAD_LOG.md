# Group A — CICIoT2023 Primary Papers: Download & Reading Log

Folder: `~/workspace/fl-ids-papers/ciciot2023/` — all 11 papers filed here as their
first/primary dataset is CICIoT2023 (other datasets used are noted per paper).
Only open-access sources were used. No paywall was bypassed, no sci-hub/pirate
source, no login. PDFs were verified with `pdfinfo` + first-page title check.
"Read in full" below means the paper body (abstract through conclusions) was
read; reference lists and, where noted, the appendix proofs were not read line
by line. Intro/related-work sections were read in full for A4, A8, A10; for the
other downloaded papers they were skimmed and method/results/discussion/
conclusions were read in full.

## Summary table

| # | Paper | Downloaded | Size | Pages | Source URL used | Read in full |
|---|-------|-----------|------|-------|-----------------|--------------|
| A1 | Neto et al. 2023, CICIoT2023 dataset (Sensors 23(13):5941) | Yes | 2,918,541 B | 26 | https://www.mdpi.com/1424-8220/23/13/5941/pdf | Partial — §§3–6 read in full; §1–2 (intro/related work) skimmed |
| A2 | Bilal et al. 2026, Dataset-centric FL-IDS (Sci Rep 16:2683) | Yes | 7,452,473 B | 19 | https://www.nature.com/articles/s41598-025-32567-w.pdf | Partial — Methodology/Results/Discussion/Conclusion read in full; intro/related work skimmed |
| A3 | Beshah et al. 2025, FedDWC (Sci Rep 15:34036) | Yes | 4,488,239 B | 26 | https://link.springer.com/content/pdf/10.1038/s41598-025-13204-y.pdf (DOI 10.1038/s41598-025-13204-y; PMC12484664) | Partial — framework/experiments/results/conclusion read in full; intro/related work skimmed; appendix convergence proofs not read |
| A4 | Nayak & Reddy 2026, Byzantine-robust FL edge IDS (Discover AI 6:1409) | Yes | 2,374,077 B | 17 | https://link.springer.com/content/pdf/10.1007/s44163-026-02405-7.pdf | Yes (body §§1–9; references not read) |
| A5 | QAFL 2026, Quantization-aware FL (Future Internet 18(11):638) | Yes | 4,389,689 B | 36 | https://www.mdpi.com/1999-5903/18/11/638/pdf | Partial — §§3–7 read in full; §§1–2 (intro/related work) skimmed |
| A6 | Alzubaidi 2025, Flower FL-IoT (ETASR 15(6):30470–30476) | **No PDF file saved** | — | 7 | https://etasr.com/index.php/ETASR/article/download/11630/6019/74390 (DOI 10.48084/etasr.11630) | **Yes — full text read via the publisher PDF text** (browser fetch of the same publisher PDF URL). Direct curl download returns a Cloudflare "One moment, please" challenge page, not the PDF. Open access (CC-BY 4.0); not paywalled, technically blocked for curl. |
| A7 | Albanbay et al. 2025, FL-IDS data scaling (J Sens Actuator Netw 14(4):78) | Yes | 2,202,143 B | 24 | https://www.mdpi.com/2224-2708/14/4/78/pdf | Partial — §§3–6 read in full; §§1–2 (intro/related work) skimmed |
| A8 | Azher & Usman 2026, FL CNN-BiLSTM-Attention + XAI for IoMT (JEPCS 3(1), JEPCS-2026-0301-0008) | Yes | 1,572,996 B | 14 | https://jepcs.org/index.php/jepcs/article/download/8/3/41 | Yes (body §§1–7; references not read) |
| A9 | Telkom University thesis 2025, FedAvg/FedProx on CICIoT2023 (Herlambang et al.) | **Full thesis: No. Abstract PDF: Yes** — `telkom-thesis-2025-fedavg-fedprox-ABSTRACT-ONLY.pdf`, 49,250 B, 1 page | — | https://repositori.telkomuniversity.ac.id/pustaka/files/241416/abstract/federated-learning-approaches-for-iot-intrusion-detection-based-on-fedavg-and-fedprox-on-iid-and-non-iid-data-dalam-bentuk-buku-karya-ilmiah.pdf | **PARTIAL — abstract read in full; method/results/tail NOT read (full text not publicly available)**. Both the Open Library page and the repository catalogue page link ONLY the English abstract and Indonesian abstract (abstraksi) PDFs; the full-text/availability page requires login ("Silahkan login terlebih dahulu"). Web search + Semantic Scholar (API rate-limited, 429 — not retried) found no open full-text copy (no ResearchGate copy; the ICoICT 2025 conference version is on IEEE Xplore, paywalled, not bypassed). Abstract (read in full): DNN + XGBoost feature-importance selection, FedAvg vs FedProx, IID and non-IID, CICIoT2023. IID best FedAvg + feature selection 97.76% accuracy; non-IID best FedProx (µ=1.0) + feature selection 96.92%. |
| A10 | Mishra & Siva 2026, Federated hybrid DL (Research Square preprint, DOI 10.21203/rs.3.rs-10580856/v1) | Yes | 1,429,550 B | 26 | https://www.researchsquare.com/article/rs-10580856/v1.pdf | Yes (body §§1–12; references not read) |
| A11 | MOFL-CyberNet 2026 (Al-madani & Xu, Comput Intell 42(3):e70236) | **No — paywalled** | — | — | https://onlinelibrary.wiley.com/doi/10.1111/coin.70236 (Wiley PDF endpoint returned HTTP 403; Semantic Scholar API reports openAccessPdf status CLOSED) | No — full text not read. Abstract only (from Wiley page): Cross-Attention Transformer (5.0M params) + NSGA-II Pareto-optimal aggregation + DP/secure aggregation; 97.86% detection accuracy, 47% latency reduction, 36% energy savings on 4 datasets totalling 27M+ samples (NSL-KDD, EDGE-IIoTset, CICIDS-2018, CIC-IoT-2023). |

Totals: 8 of 11 full PDFs downloaded and verified (26.8 MB); A6 read in full via
publisher PDF text but no local PDF file (Cloudflare block); A9 full thesis NOT
downloadable (login-gated) — only its 1-page English abstract PDF was downloaded
and read in full, saved as `telkom-thesis-2025-fedavg-fedprox-ABSTRACT-ONLY.pdf`
so the partial status is explicit; A11 paywalled (Wiley, confirmed closed).

## Per-paper key method + key results (papers read)

### A1 — Neto et al. 2023, CICIoT2023 dataset paper (Sensors)
- **Method:** Real testbed, 105 IoT devices (67 IP + 38 Zigbee/Z-Wave via 5 hubs);
  attacks executed by Raspberry Pis as malicious IoT agents against victim IoT
  devices; traffic captured via network tap + Wireshark (548 GB pcap), features
  extracted with DPKT into CSVs (47 features, window sizes 10/100 packets).
  33 attacks in 7 categories (DDoS 33.98M rows, DoS 8.09M, Mirai 2.63M, benign
  1.10M; total 46,686,579 rows). Benchmark: 80/20 split, LR/Perceptron/AdaBoost/
  Random Forest/DNN on binary (2-class), 8-class (category) and 34-class
  (individual attack) tasks.
- **Results:** Binary: all methods >98% accuracy; RF best (acc 99.68%, F1 96.53%),
  DNN acc 99.44%, F1 94.03%. 8-class: RF acc 99.44%, F1 71.93%; DNN acc 99.11%,
  F1 69.73%; LR/Perceptron/AdaBoost collapse (acc 35–87%, F1 37–56%).
  34-class: RF acc 99.16%, F1 71.40%; DNN acc 98.61%, F1 67.23%. Web and
  brute-force classes are the hardest (often confused with benign/Recon/spoofing).
- **Other datasets:** none (this IS the dataset paper).

### A2 — Bilal et al. 2026, dataset-centric FL-IDS (Sci Rep)
- **Method:** FedAvg vs FedProx (µ=0.001) vs FedNova, × LSTM (2-layer, 64+32)
  and Transformer encoder (2 blocks, 4 heads), on Edge-IIoTset (6 clients, by
  device type), CICIoT2023 (10 clients, by device group), TII-SSRC-23 (5 clients,
  stratified random), plus a combined 3-client setting (one dataset per client).
  Labels harmonised to 4 families, 40 common numeric features, z-score norm;
  50 rounds (100 combined), 5 local epochs, batch 128. CICIoT2023 evaluated as
  8 classes (7 attacks + normal).
- **Results:** CICIoT2023 — best FedNova-Transformer: acc 97.0%, F1 95.2, AUC
  98.0 (FedAvg-Transformer 96.0%/93.2; FedProx-Transformer 96.5%/94.2).
  Edge-IIoTset best FedNova-Transformer 98.0% acc, F1 96.5. TII-SSRC-23 best
  FedNova-Transformer 95.0% acc, F1 93.0. Combined: FedNova-Transformer 94.2%
  acc, F1 91.7; FedNova reaches 95% accuracy in 40 rounds vs 50 (FedAvg),
  ~20% less communication (1200 vs 1500 MB) and 80 vs 100 min. Cross-dataset:
  single-dataset models transfer poorly; joint 3-dataset training reaches
  88–90% F1 on every test set. Main confusions: DDoS↔DoS, Injection↔InfoGather.
- **Other datasets:** Edge-IIoTset, TII-SSRC-23 (equal partners in the design).

### A3 — Beshah et al. 2025, FedDWC (Sci Rep)
- **Method:** Dynamic Weighted Clustered FL: bi-level optimisation — clients
  clustered by data-distribution similarity (EM-style assignment to cluster
  centroids), per-cluster models, plus dynamic per-client weights β adjusted
  each round by whether the client's accuracy beat the previous global
  accuracy (reward/penalty ξ). Lightweight CNN; Dirichlet non-IID
  (α=0.1 inter-cluster, α=10 intra-cluster); baselines FedAvg, FedProx, IFCA.
  Datasets: IoTID20 and CICIoT2023 (DDoS + normal traffic only).
- **Results:** Non-IID, 10 clusters / 200 devices: FedDWC 99.21% (IoTID20) and
  99.10% (CICIoT2023) vs FedAvg 97.31%/97.33%, FedProx 97.90%/97.90%, IFCA
  98.20%/98.02% — i.e. +1.9/+1.31/+1.01 pts over FedAvg/FedProx/IFCA on
  IoTID20. Ablation (IoTID20 non-IID): no dynamic weighting 98.25%, no
  clustering 97.87% (vs 99.21% full). Converges from round 1 vs ~4–5 rounds
  for baselines. Scales to 500 devices (99.31%) and 1000 devices (99.41%).
  Note: paper text once writes "99.56 to 99.10%" for CICIoT2023 scaling —
  inconsistent with its own Table 2 (98.56 → 99.10); Table 2 used here.
- **Other datasets:** IoTID20 (headline dataset alongside CICIoT2023).

### A4 — Nayak & Reddy 2026, Byzantine-robust FL edge IDS (Discover AI)
- **Method:** Compact CNN–BiLSTM detector (~6,322 params, 24.7 KB) with 5
  aggregators (FedAvg, coordinate-median, trimmed-mean β=0.35, multi-Krum,
  FLTrust with 8,000-sample server root set) under Dirichlet non-IID
  (α=0.3, K=20 clients, 40 rounds); 3 poisoning attacks (sign-flip λ, label
  flip, model replacement), attacker fraction swept f=0.05–0.45; 641 runs,
  5 seeds, 95% CIs, Holm-corrected paired tests, MCC as primary metric;
  client-level DP variant with Rényi accounting; detector ported in C to a
  physical ESP32.
- **Results:** Clean CICIoT2023: all aggregators F1 0.989–0.990. Under 30%
  sign-flipping, FedAvg MCC collapses 0.979 → 0.000 on CICIoT2023, while
  FLTrust (MCC 0.981) and multi-Krum (0.980) are untouched (ΔMCC 0.001,
  p=1.000). Breakdown points (sign-flip): FedAvg 0.05, median/trimmed-mean
  0.20, multi-Krum 0.45, FLTrust >0.45. Robustness costs clean accuracy on
  harder datasets (TON_IoT FedAvg F1 0.838 vs median 0.574). DP is a
  negative result: every budget (ε=8.84 at z=4 up to ε=250,046 at z=0.01,
  δ=1e-5) gives MCC ≈ 0 — client-level DP infeasible at this size/cohort.
  ESP32: 23.53 ms/inference, 42.5 inf/s, 24.7 KB flash + 5.0 KB SRAM.
- **Other datasets:** TON_IoT, Edge-IIoTset (CICIoT2023 is primary).

### A5 — QAFL 2026, Quantization-aware FL (Future Internet)
- **Method:** QAT (fake quantisation, STE; weights bw∈{32,8,4}, activations
  8-bit) + stochastic uplink quantisation bu∈{32,8,4,2} with optional error
  feedback; server-announced fixed-range quantisation (τ from lower median
  of per-layer p90 reports, κ=2) as format-enforced ℓ∞ clipping; aggregators
  FedAvg/FedProx/median/trimmed-mean (+SCAFFOLD, distance-from-median
  filter); K=20, Dirichlet α∈{0.1,0.5,1.0}, 100 rounds; attacks: label-flip,
  scaled sign-flip (λ=10), ALIE, IPM, Min–Max, worst-case in-range; 876
  runs; datasets CICIoT2023 (8 classes, 124,163 sampled records),
  Edge-IIoTset, TON_IoT; macro-F1 primary.
- **Results:** 8-bit weights cost −0.17 macro-F1 pts vs FP32 (58.81 vs 58.98
  mean; n.s.), 4-bit −0.51 pts; PTQ ≈ QAT (58.57 vs 58.72/58.35) — QAT
  unnecessary for these compact models. 2-bit updates without error feedback
  match FP32 (59.26) with 15.9× less uplink/round and 17.2× less traffic to
  95% of FP32 F1 (0.71 vs 12.20 MB); WITH error feedback 2-bit loses 5.3 pts
  (53.73, p=0.0001) — residual grows 9–18× the update. Fixed-range (κ=2)
  cuts 20% sign-flip impact from 59.1 → 3.8 ΔF1 with plain FedAvg, but
  fails at f=0.3 (57.9); worst-case in-range attacker defeats FedAvg from
  f≈0.2; distance-from-median filter best at f=0.3 (≤1.0 pt sign-flip).
  FP32 FedAvg macro-F1: CICIoT2023 62.87, Edge-IIoTset 63.28, TON_IoT 50.79
  (centralised 67.34/78.67/57.40; local-only 36.80/41.88/30.45). 4-bit MLP
  8.69 KB (6.4× smaller), est. 26.5 nJ/inference vs 207.6 nJ FP32.
- **Other datasets:** Edge-IIoTset, TON_IoT (CICIoT2023 is primary; attack
  experiments CICIoT2023 only).

### A6 — Alzubaidi 2025, Flower FL-IoT (ETASR)
- **Method (read in full via publisher PDF text; no local PDF file):**
  Flower framework, one client per dataset (CICIoT2023, Bot-IoT, UNSW-NB15),
  shared MLP (Dense 256 → Dropout 0.3 → Dense 128 → BatchNorm → Dropout 0.2
  → BatchNorm → Dense 64 → Dense 2 softmax); per-dataset preprocessing
  (CICIoT2023 46 features, Bot-IoT 44, UNSW-NB15 49; log1p→z-score for
  heavy-tailed numerics, one-hot categoricals); clients' features hashed to
  a common 1024-D vector (sklearn FeatureHasher) for one global model;
  FedAvg; 70/10/20 split; 10 epochs; Gemini LLM explains positive alerts.
- **Results:** Per-dataset accuracy — CICIoT2023 96% (loss 0.09), Bot-IoT
  94% (loss 0.14), UNSW-NB15 97% (loss 0.08); aggregated model 95%
  (loss 0.12). Discussion notes the aggregated model is worse than two of
  the locals but generalises across environments; Bot-IoT's imbalance gives
  103,935 false positives. Communication: ~309,570 float32 scalars/model
  ≈ 1.24 MB; ~7.44 MB/round for 3 clients. No FL-vs-centralised comparison
  and no per-class metrics beyond the confusion matrices; LLM explanations
  are qualitative examples only.
- **Other datasets:** Bot-IoT, UNSW-NB15 (one client each; CICIoT2023 is
  one of three equal clients).

### A7 — Albanbay et al. 2025, FL-IDS data scaling (J Sens Actuator Netw)
- **Method:** FedAvg only; DNN (128-64-32), CNN (1D conv 64/32, k=3), and
  CNN+BiLSTM (64 BiLSTM units) on a stratified 3,840,326-record CICIoT2023
  subsample (250k benign, ~1.1M non-DDoS, 2.5M DDoS = 10 DDoS classes ×
  250k); non-IID equal partitions across 10/50/100/150 clients; 20 rounds,
  10 local epochs, batch 1024, Adam lr 0.001; centralised baselines; models
  also benchmarked on Raspberry Pi 5.
- **Results:** 10 clients — CNN best: acc 95.27%, macro-F1 94.92 (DNN 94.95%/
  94.45; CNN+BiLSTM 94.97%/94.58; centralised CNN 95.10%/93.48). Accuracy
  falls with scale: at 150 clients CNN 93.98% (F1 93.32), DNN 92.58%,
  CNN+BiLSTM 87.82% (F1 87.83). CNN converges in 2–4 rounds at all scales;
  CNN+BiLSTM needs >15 rounds at 100–150 clients. Confusions: DDoS SYN
  Flood vs SynonymousIP Flood; heterogeneous non-DDoS class. Pi 5 (Table 8):
  CNN ~104–109 ms/sample inference, ~70–76 °C, 92% CPU; CNN+BiLSTM up to
  85.9 °C at 10 clients. (Note: the paper's discussion text claims ~1.4
  ms/sample for CNN — inconsistent with its own Table 8; Table 8 values
  used here.)
- **Other datasets:** none (CICIoT2023 only).

### A8 — Azher & Usman 2026, FL CNN-BiLSTM-Attention + XAI for IoMT (JEPCS)
- **Method:** 3 simulated hospital nodes, FedAvg (10 rounds × 5 local
  epochs), CNN (64 filters, k=3) → BiLSTM (128 units) → attention → Dense
  64 → softmax; node-level SMOTE on training data only; SHAP
  KernelExplainer (500-instance k-means background, 50 samples). Datasets:
  full ECU-IoHT (111,207 records; DoS 639 vs Smurf 77,920 ≈ 1:122) and a
  computationally constrained subset of 10 of 169 CICIoT2023 CSV files
  (50k/node/round subsampling). IID partitions; simulated sequentially on
  one Colab T4 machine; no DP/secure aggregation.
- **Results:** ECU-IoHT: 94.02% acc, weighted F1 0.9540, ROC-AUC 0.9975, MCC
  0.8771, FAR 0.0043 — slightly below centralised LightGBM (96.12%, F1
  0.9673) and BiLSTM (94.19%). Rare DoS: recall 0.91 but precision 0.11.
  CICIoT2023 subset: 62.13% acc, precision 0.7691, ROC-AUC 0.9410, FAR
  0.0301 (BiLSTM 63.03% acc; LightGBM 31.29%). Convergence: 14.74% (round 1)
  → 93.69% (round 3) → 94.37% (round 10) on ECU-IoHT. SHAP: Length and
  Protocol largest effects for the No Attack class. No no-SMOTE ablation;
  single seed; CICIoT2023 result is a 10-file subset, not a full benchmark.
- **Other datasets:** ECU-IoHT is the PRIMARY dataset (full); CICIoT2023 is
  secondary (10/169 files). Filed in ciciot2023/ per Group A assignment.

### A9 — Telkom thesis 2025 (Herlambang et al.) — PARTIAL (abstract only)
- **Card status: PARTIAL — full thesis not publicly downloadable; abstract read in full.**
  Full-text attempts: Open Library page + repository catalogue page both link
  only the English abstract and Indonesian abstract (abstraksi) PDFs; the
  availability page demands login ("Silahkan login terlebih dahulu"); web search
  found no ResearchGate or other open copy; Semantic Scholar API returned 429
  (rate-limited, not retried); the ICoICT 2025 conference version is IEEE
  Xplore (paywalled, not bypassed). Retrievable via university-email access.
- **What was read:** the 1-page English abstract PDF, in full (saved as
  `telkom-thesis-2025-fedavg-fedprox-ABSTRACT-ONLY.pdf`, 49,250 B).
  Method/results/tail were NOT read — they are not publicly available.
- **Method (from abstract):** Collaborative IDS (CIDS) on CICIoT2023; DNN model;
  feature selection by XGBoost Feature Importance Gain; FedAvg vs FedProx on
  IID and non-IID splits. Stated gap: prior work did not explicitly evaluate
  the effect of FedProx regularisation strength (µ) under non-IID data.
- **Results (from abstract, NOT verified against full text):** IID best FedAvg
  + feature selection 97.76% accuracy; non-IID best FedProx (µ=1.0) +
  feature selection 96.92% accuracy. No other metrics (precision/recall/F1,
  per-class, rounds, clients) are given in the abstract.

### A10 — Mishra & Siva 2026, Federated hybrid DL (Research Square preprint)
- **Method (as executed — NOT as titled):** Phase-1 pipeline only fully
  executed: cleaning/encoding, feature selection (variance + mutual
  information + correlation), training-only SMOTE, 5-client IID/non-IID
  partitions, VAE-ready exports, on 200k-row samples of N-BaIoT (13 feats,
  5 classes), CICIoT2023 (31 feats, 35 classes) and BoT-IoT (42 feats,
  2 classes in the sample). Phase-2 models trained INDIVIDUALLY per dataset
  (centralised, not federated): CNN, LSTM, BiLSTM, hybrid
  CNN-BiLSTM-Attention-Tiny-Transformer, RF, XGBoost, hybrid deep-feature
  XGBoost. **No federated aggregation was executed** — FedProx and the VAE
  anomaly branch are proposed/future work (stated in the paper itself).
- **Results (macro-averaged across the 3 datasets):** XGBoost best F1 0.8692
  (acc 0.9246, ROC-AUC 1.0000); hybrid deep-feature+XGBoost F1 0.8576
  (acc 0.9211); RF F1 0.8614; hybrid deep model F1 0.8288 (acc 0.8980);
  CNN 0.8048, LSTM 0.7966, BiLSTM 0.7875. CICIoT2023 is the hardest
  (35 classes, extreme imbalance — multiclass train imbalance still
  17,382 even after balancing; binary imbalance 37.11 → 1.00).
- **Other datasets:** N-BaIoT, BoT-IoT (equal partners; CICIoT2023 is the
  hardest of the three).

### A11 — MOFL-CyberNet 2026 (Al-madani & Xu) — NOT downloaded, paywalled
- Not read (abstract only, see table). Do NOT cite as read. If the review
  needs it, obtain via university email access (per standing instruction)
  or an open mirror if one appears.
