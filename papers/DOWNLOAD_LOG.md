# DOWNLOAD_LOG.md — Recent Trio Literature Review: all 45 papers (download + full read)

Date: 2 December 2026. Scope: 21 primary + 24 related = 45 entries.
Folders (by dataset): `ciciot2023/` · `diad-2024/` · `datasense-2025/` · `related-fl/` · `surveys/`
Zip (papers only, no datasets): `~/workspace/fl-ids-papers.zip`

Rules followed: open-access sources only (publisher OA PDFs, arXiv, PMC/EuropePMC,
ResearchGate open copies, institutional repositories). No paywall bypass, no sci-hub,
no logins. Paywalled / not-found items are recorded as such, never claimed as downloaded.
Every downloaded PDF was verified (`pdfinfo` + first-page title check). A paper is marked
FULL only if its full text was read; PARTIAL means method + core results read but a
section/tail was not extracted, or it was read via a preprint/secondary source.

## Totals (verified on disk, 2 Dec 2026)

- PDF files on disk: **35** (100 MB total, all verified as PDFs via pdfinfo)
- Papers read in full (FULL): **26 + upgrades below** — see per-paper table
- Papers read partially (PARTIAL): **14** (Telkom thesis; FedSTGCN; FedGen-AI is FULL-content via OA HTML, no local PDF; + 11 surveys/background — several of those were in fact read FULL, see table)
- No paper exists (README-only): **1** — Hariri (GitHub, no paper)
- Paywalled / not found (no local PDF): **9** — MOFL-CyberNet (Wiley), Rabbani 2025 DIAD (IEEE), Khan 2026 (Springer $29.95), Abdulrazzaq & Toker 2026 (IEEE, DOI found: 10.1109/iisec69317.2026.11418406, no standalone copy), Alzubaidi 2025 (read in full via publisher text, Cloudflare blocks curl — no local PDF), Popoola 2021 (read in full via MMU repository text, Figshare 403 — no local PDF), FedGen-AI 2026 (read in full via OA HTML, Emerald bot-wall — no local PDF), Sharmin 2026 (OA CC-BY but ScienceDirect bot-blocked/rate-limited — retry from a browser/university network), Ullah & Mahmoud 2020 IoTID20 (Springer paywall; ResearchGate copy bot-blocked)
- Papers needing university email / library access: MOFL-CyberNet, Rabbani 2025, Khan 2026, Abdulrazzaq & Toker 2026, Sharmin 2026, Ullah & Mahmoud 2020, FedSTGCN (main paper), FedGen-AI (PDF)

## A. Primary — CICIoT2023 (11) — folder `ciciot2023/`

| # | Paper | Downloaded | File (size, pages) | Source URL | Read | Key method + results |
|---|---|---|---|---|---|---|
| A1 | Neto et al. 2023, CICIoT2023 dataset, Sensors 23(13):5941 | YES | neto-2023-ciciot2023-dataset.pdf (2,918,541 B, 26 pp) | mdpi.com/1424-8220/23/13/5941/pdf | PARTIAL (§§3–6 full; intro/related skimmed) | 105 devices, 33 attacks, 7 categories, 46,686,579 rows. Binary RF F1 96.53%; 8-class F1 71.93%; 34-class F1 71.40%. |
| A2 | Bilal et al. 2026, Dataset-centric FL-IDS, Sci Rep 16:2683 | YES | bilal-2026-dataset-centric-fl-ids.pdf (7,452,473 B, 19 pp) | nature.com/articles/s41598-025-32567-w.pdf | PARTIAL (Method/Results/Discussion/Conclusion full) | FedAvg/FedProx/FedNova × LSTM/Transformer. CICIoT2023 FedNova-Transformer F1 95.2%. Cross-dataset up to −30 pp macro-F1; joint federation restores ~88–90%. |
| A3 | Beshah et al. 2025, FedDWC, Sci Rep 15:34036 | YES | beshah-2025-feddwc.pdf (4,488,239 B, 26 pp) | link.springer.com/content/pdf/10.1038/s41598-025-13204-y.pdf (PMC12484664) | PARTIAL (framework/experiments/results full; appendix proofs not read) | Clustered FL + dynamic weighting. Non-IID 10 clusters/200 devices: FedDWC 99.10% CICIoT2023 vs FedAvg 97.33%. DDoS-only binary. |
| A4 | Nayak & Reddy 2026, Byzantine-robust FL edge IDS, Discover AI 6:1409 | YES | nayak-reddy-2026-byzantine-fl-edge-ids.pdf (2,374,077 B, 17 pp) | link.springer.com/content/pdf/10.1007/s44163-026-02405-7.pdf | FULL (§§1–9) | CNN–BiLSTM ~6,322 params. Clean F1 0.989–0.990. 30% sign-flip: FedAvg MCC 0.979→0.000; FLTrust 0.981, multi-Krum 0.980. Client DP: MCC ≈ 0 at every usable ε. |
| A5 | QAFL 2026, Quantization-aware FL, Future Internet 18(11):638 | YES | qafl-2026-quantization-aware-fl.pdf (4,389,689 B, 36 pp) | mdpi.com/1999-5903/18/11/638/pdf | PARTIAL (§§3–7 full; intro skimmed) | 876 runs. 8-bit weights + 4-bit updates retain 99.7% FP32 macro-F1 (58.81 vs 58.98). Fixed-range cuts 20% sign-flip damage 59.1→3.8 pp. FP32 FedAvg macro-F1 CICIoT2023 62.87. |
| A6 | Alzubaidi 2025, Flower FL-IoT, ETASR 15(6):30470–30476, DOI 10.48084/etasr.11630 | NO local PDF — Cloudflare blocks curl | — (read via publisher PDF text) | etasr.com/index.php/ETASR/article/download/11630/6019/74390 | FULL (via publisher text) | Flower, one client per dataset, shared MLP, FedAvg. CICIoT2023 96%, BoT-IoT 94%, UNSW-NB15 97%, aggregate 95%. No centralised control. |
| A7 | Albanbay et al. 2025, FL-IDS data scaling, J Sens Actuator Netw 14(4):78 | YES | albanbay-2025-fl-ids-data-scaling.pdf (2,202,143 B, 24 pp) | mdpi.com/2224-2708/14/4/78/pdf | PARTIAL (§§3–6 full) | FedAvg, DNN/CNN/CNN+BiLSTM, 10–150 clients. CNN ~98% acc; CNN+BiLSTM drops to 87.82% at 150 clients. Pi 5 latency in Table 8 (~104 ms) contradicts text (~1.4 ms). |
| A8 | Azher & Usman 2026, FL CNN-BiLSTM-Attention + XAI for IoMT, JEPCS 3(1) | YES | azher-usman-2026-fl-cnn-bilstm-iomt.pdf (1,572,996 B, 14 pp) | jepcs.org/index.php/jepcs/article/download/8/3/41 | FULL (§§1–7) | ECU-IoHT 94.02% acc, F1 0.9540. CICIoT2023 subset (10/169 files) only 62.13% acc — secondary dataset, not a full benchmark. |
| A9 | Telkom thesis 2025, FedAvg/FedProx on CICIoT2023 | Abstract PDF only | telkom-thesis-2025-fedavg-fedprox-ABSTRACT-ONLY.pdf (49,250 B, 1 p) | repositori.telkomuniversity.ac.id (abstract PDF) | PARTIAL — abstract only; method/results/tail NOT read (full text login-gated; ICoICT version IEEE paywalled) | Abstract only: FedAvg+FS IID 97.76% acc; FedProx (μ=1.0)+FS non-IID 96.92% acc. |
| A10 | Mishra & Siva 2026, Federated hybrid DL, Research Square preprint rs-10580856/v1 | YES | mishra-siva-2026-federated-hybrid-dl.pdf (1,429,550 B, 26 pp) | researchsquare.com/article/rs-10580856/v1.pdf | FULL (§§1–12) | NO federated results executed — FedProx/VAE are future work. Centralised baselines only: XGBoost macro-F1 0.8692 best. Do NOT cite as FL evidence. |
| A11 | MOFL-CyberNet 2026, Comput Intell 42(3):e70236, DOI 10.1111/coin.70236 | NO — paywalled | — | onlinelibrary.wiley.com/doi/10.1111/coin.70236 (PDF 403; S2 OA closed) | NO — abstract only | Abstract figures only: 97.86% acc, 47% latency cut, 36% energy saving. Needs university access. |

## B. Primary — DIAD-2024 (5) — folder `diad-2024/`

| # | Paper | Downloaded | File (size, pages) | Source URL | Read | Key method + results |
|---|---|---|---|---|---|---|
| B1 | Rabbani et al. 2025, DIAD original, IEEE IoT J 12(10):13625–13643, DOI 10.1109/JIOT.2024.3522863 | NO — paywalled | — | IEEE Xplore; S2 OA empty; OpenAlex is_oa:false | NO | No baseline numbers verified. Needs university email. |
| B2 | Ghosh et al. 2025, TACNet, Sci Rep s41598-025-32697-1 | YES | ghosh-2025-tacnet.pdf (3,926,270 B, 25 pp) | nature.com/articles/s41598-025-32697-1.pdf | FULL | Multi-scale 1D-CNN + LSTM + attention. DIAD 99.97% acc/prec/rec/F1 (1.67M-row subsample). Table 9 p-values inconsistent with text (only accuracy significant). |
| B3 | Mgungile & Tonkal 2026, Scalable IDS big-data, TUJE 10(1):230–243 | YES | mgungile-tonkal-2026-scalable-ids-big-data.pdf (1,460,989 B, 14 pp) | dergipark.org.tr/en/download/article-file/5286501 | FULL | ANOVA FS 84→30. Binary CNN–LSTM 94.08%. Multi-class DT 98.25% beats CNN–LSTM 88.30%. |
| B4 | Hariri, DIAD diffusion + BiRNN, GitHub only | NO PDF EXISTS | hariri-diad-diffusion-birnn-README.md (3,049 B, README copy, NOT a paper) | github.com/Sabrin-Hariri/CIC-IoT-DIAD-2024-... | README read in full; no paper to read | README claim only: 99% accuracy. Grey literature, do not cite as peer-reviewed. |
| B5 | Khan et al. 2026, Behavioural biometrics, Springer ICETIS, DOI 10.1007/978-3-032-22426-2_24 | NO — paywalled ($29.95) | — | link.springer.com/chapter/10.1007/978-3-032-22426-2_24 | NO — abstract only | Abstract: XGBoost >98% acc, >95% prec/rec on 4 classes. "Behavioural biometrics" = network-traffic behaviour, not keystroke biometrics. |

## C. Primary — DataSense / CIC-IIoT-2025 (5) — folder `datasense-2025/`

| # | Paper | Downloaded | File (size, pages) | Source URL | Read | Key method + results |
|---|---|---|---|---|---|---|
| C1 | Firouzi et al. 2025, DataSense dataset, Electronics 14, 4095 | YES | firouzi-2025-datasense-dataset.pdf (8,960,800 B, 44 pp) | mdpi.com/2079-9292/14/20/4095/pdf | FULL | 40 devices, 50 attacks (Table 4 lists 49), 84 features (76 network + 8 sensor). 50-class RF F1 0.8439 orig / 0.8221 with FS; 8-class RF 0.9780; binary DL 0.98–0.99. Hardest: BruteForce 0.58, MitM 0.75. |
| C2 | Ugurlu & Dogru 2026, BOSE, Appl Sci 16, 7919 | YES | ugurlu-dogru-2026-bose.pdf (3,336,176 B, 41 pp) | mdpi.com/2076-3417/16/16/7919/pdf | FULL | Hybrid FS 84→46 + Optuna stacking. 50-class macro-F1 88.43 ± 0.16% (best comparable); XGBoost 87.90%. Model 309 MB. |
| C3 | Obeten & Aliu 2026, Network dominance / MITM, ResearchSquare rs-9889062/v1 | YES | obeten-aliu-2026-network-dominance-mitm.pdf (1,157,251 B, 26 pp) | researchsquare.com/article/rs-9889062/v1.pdf | FULL | XGBoost network-only macro-F1 0.9890 binary, 0.9819 7-class; telemetry-only ≤0.61. Fusion lift ≈ 0 except MITM (~10% telemetry). |
| C4 | Al-Shibly et al. 2026, GWO feature selection, Front Artif Intell 9:1932015 | YES | al-shibly-2026-gwo-iiot-ids.pdf (1,116,517 B, 14 pp) | frontiersin.org/.../10.3389/frai.2026.1932015/pdf | FULL | GWO top-10 (85.92% cut), 8 classes (NOT 50-class). Holdout RF macro-F1 0.9389; not significantly better than Boruta (p=0.275). |
| C5 | Abdulrazzaq & Toker 2026, LLMs vs RF, IISEC 2026 pp.456–461 | NO — IEEE paywalled, no standalone copy | — | DOI found via Crossref: 10.1109/iisec69317.2026.11418406 | NO | Second-hand only via BOSE: binary, GPT-5.1/Gemini 2.5 Pro vs RF, best F1 91.23%, LLMs "unsuitable for real-time IDS". Needs university access. |

## D. Related — federated / cross-dataset FL (13) — folder `related-fl/`

| # | Paper | Downloaded | File (size, pages) | Source URL | Read | Key method + results |
|---|---|---|---|---|---|---|
| D1 | Popoola et al. 2021, Fed+ fusion, IEEE VTC2021-Fall | NO local PDF — Figshare 403 | — (read via MMU repository text) | DOI 10.1109/VTC2021-Fall52928.2021.9625505 | FULL (via repository text) | Fed+ acc 99.27±0.79%, F1 97.50±2.55%. Local in-domain F1 94.91% collapses cross-network (WN1→WN3 acc 29.19%). |
| D2 | Sarhan et al. 2023, CTI FedAvg NetFlow, J Netw Syst Manag 31 | YES | sarhan-2023-fedavg-netflow.pdf (714,411 B, 15 pp) | arxiv.org/pdf/2111.02791 | FULL | FL binary DNN 90.83% UNSW / 93.04% BoT vs centralised 99.38%/93.83%. BoT→UNSW localised acc 51.34%, F1 7.89%. |
| D3 | Sarhan et al. 2022, HBFL blockchain | YES | sarhan-2022-hbfl-blockchain.pdf (513,548 B, 18 pp) | arxiv.org/pdf/2204.04254 | FULL | Hierarchical FL + blockchain. HBFL mean per-attack acc 99.71% vs no-CTI 60.53%. Single dataset. |
| D4 | Sarhan et al. 2022, NetFlow vs CICFlowMeter, Big Data Research 30:100359 | YES | sarhan-2022-netflow-vs-cicflowmeter.pdf (657,960 B, 12 pp) | arxiv.org/pdf/2104.07183 | FULL | NO federated learning in this paper. RF NetFlow: NF-BoT 100% acc vs CIC-BoT 98.24%. |
| D5 | Hamdouchi & Idri 2026, FedAvg/FedProx/FedSGD, Complex Systems 34(4) | YES | hamdouchi-idri-2026-fedavg-fedprox-nf.pdf (12,328,269 B, 34 pp) | content.wolfram.com/.../34-4-7.pdf | FULL | 144 configs. Best NF-ToN DNN_R50_PROX_30 acc 97.80%; NF-BoT CNN_R50_PROX_5 acc 99.87%. FedProx slightly more stable than FedAvg. |
| D6 | Ma et al. 2025, FedT-DQN, Sci Rep 16:1919 | YES | ma-2025-fedt-dqn.pdf (2,849,171 B, 17 pp) | nature.com/articles/s41598-025-31664-0.pdf | FULL | Transformer aggregator + DQN. Best acc 0.9987 BoT, 0.9984 ToN, 0.9957 UNSW, 0.9922 CIC. Multiclass BoT weak 0.8821. |
| D7 | Mohammed & Ali 2025, FedAvg vs FedProx, Sinkron 9(4) | YES | mohammed-ali-2025-fedavg-fedprox-nslkdd.pdf (1,426,770 B, 11 pp) | jurnal.polgan.ac.id/.../15017/3520 | FULL | NF-BoT K=10: FedProx F1 0.9953 vs FedAvg 0.8895; FedAvg recovers to 0.9973 at K=30. |
| D8 | Singh et al. 2025, Sentinel personalised FL, arXiv:2510.23019 | YES | singh-2025-sentinel-personalised-fl.pdf (9,319,641 B, 13 pp) | arxiv.org/pdf/2510.23019 | FULL | IoTID20 α=0.1: Sentinel-III macro-F1 78.22% vs FedAvg 13.07%, FedProx 31.36%. Huge variance (±12–17%). |
| D9 | Al Tfaily et al. 2025, FedGATSage, Sci Rep 15:41264 | YES | al-tfaily-2025-fedgatsage.pdf (5,445,532 B, 15 pp) | nature.com/articles/s41598-025-25175-1.pdf | FULL | FL GNN. CIC-ToN-IoT macro-F1 0.8003 vs centralised 0.8229; NF-ToN-IoT FL macro-F1 only 0.619. Comms −85%. |
| D10 | de Melo et al. 2025, Anomaly-Flow FL+GAN, IEEE Network, arXiv:2503.14618 | YES | de-melo-2025-anomaly-flow-fl-gan.pdf (901,099 B, 8 pp) | arxiv.org/pdf/2503.14618 | FULL | FL GANomaly mean cross-eval F1 0.747±0.195. Bot-IoT local F1 0.998 → 0.062 on CICIDS-2018. DDoS-only. |
| D11 | Al-Sharo et al. 2026, FedMamba-IoMT, PLOS ONE 21(8):e0355601 | YES | al-sharo-2026-fedmamba-iomt.pdf (8,619,856 B, 33 pp) | journals.plos.org/plosone/...pone.0355601 | FULL | First FL baseline on Gotham 2025: 98.90% acc. ε=3.0 DP: 97.16% Gotham. 30% malicious: 95.18% label-flip with defence. |
| D12a | Wang et al. 2025, FedSTGCN, DOI 10.1631/FITEE.2400932 | Supplement only | wang-2025-fedstgcn-SUPPLEMENT.pdf (285,618 B, 2 pp) | academax.com/...suppl-...-FITEE.2400932.pdf | PARTIAL — supplement Tables S1–S4 only; main paper paywalled/closed | Binary NF-BoT 96.77%, NF-ToN 97.25%. Multiclass weighted F1 91.78%/92.01% (main text 0.9214/0.9237 — discrepancy unresolved). |
| D12b | Gupta et al. 2026, FedGen-AI, DOI 10.1108/ijpcc-03-2025-0107 | NO local PDF — Emerald bot-wall | — (read via OA HTML, CC-BY) | emerald.com/ijpcc/article/22/1-2/1/1337504 | FULL (content, §§1–7 via HTML) | FTL + GenAI + blockchain. Edge clients 86.26% / 92% acc, F1 ~0.80. Poisoning at 15% malicious: F1 drop <4 pp with filter vs >30 pp without. §6.6 cited but missing in HTML. |

## E. Related — surveys / background (11) — folder `surveys/`

| # | Paper | Downloaded | File (size, pages) | Source URL | Read | Key method + results |
|---|---|---|---|---|---|---|
| E1 | Cantone et al. 2024, cross-dataset NIDS, arXiv:2402.10974 | YES | cantone-2024-cross-dataset-ids.pdf (1,776,626 B, 23 pp) | arxiv.org/pdf/2402.10974 | FULL | Within-dataset MCC 94.63% vs cross-dataset 29.35%. One feature alone gives MCC 69.7% within-dataset. |
| E2 | Hakim et al. 2026, cross-domain generalisation failure, arXiv:2607.00553 | YES | hakim-2026-cross-domain-generalization-failure.pdf (371,140 B, 17 pp) | arxiv.org/pdf/2607.00553 | FULL | In-domain F1 0.971–0.972 → Gotham 0.18–0.28, WUSTL 0.09–0.13. Port-bucket shortcut; dst_port_none 40.5% source vs 0.42%/0.09% targets. |
| E3 | Nguyen & Alazab 2025, FL for CTI survey, Future Internet 17(9):409 | YES | nguyen-alazab-2025-fl-cti-survey.pdf (709,842 B, 25 pp) | mdpi.com/1999-5903/17/9/409/pdf | PARTIAL (§§3–6 read; §§1–2 skimmed) | 154 studies. FedAvg 91% IID / 75% non-IID; FedProx 89%/78%; DP −7% acc. |
| E4 | Sharmin et al. 2026, FL-IDS review, Comput Sci Rev 61:100965, DOI 10.1016/j.cosrev.2026.100965 | NO — not downloaded | — | DOI only | NOT READ | OA (CC-BY) but ScienceDirect bot-blocked + Elsevier API rate-limited here; no mirror found. Retry from browser/university network. Secondary: 85.5% struggle with non-IID; 10.7% pair experiments with theory. |
| E5 | Babatola 2026, FL for distributed cyber threat detection, ResearchSquare rs-10329464/v1 | YES | babatola-2026-fl-ids-review.pdf (396,308 B, 16 pp) | researchsquare.com/article/rs-10329464/latest.pdf | FULL | PRISMA-inspired review. Non-IID principal convergence obstacle; no standard federation-aware benchmark. |
| E6 | Nur 2026, FedAvg evidence audit, J Eng High Technol | YES | nur-2026-fedavg-evidence-audit.pdf (1,263,579 B, 27 pp) | journal.privietlab.org/download.php?id=14373 | PARTIAL (§§3,5–8 read; §§2,4 skimmed) | Median alternative-aggregator gain over FedAvg +1.0 F1 pt. Only 6% test a new device/site/period; 0% state a threat model. |
| E7 | Tiwari et al. 2026, FL+XAI IDS review, IJSART 12(7) | YES | tiwari-2026-fl-xai-ids-review.pdf (628,635 B, 8 pp) | ijsart.com/.../IJSARTV12I7105793.pdf | FULL | 32 studies. Federated within ~1 pp of centralised. No FL + dual XAI + hybrid CNN–LSTM system published yet. |
| E8 | Reddy & Kumar 2026, dataset-centric IoT/IIoT review, Front Big Data 9:1878260 | YES | reddy-kumar-2026-dataset-centric-iot-iiot-review.pdf (1,371,622 B, 27 pp) | frontiersin.org/.../10.3389/fdata.2026.1878260/pdf | PARTIAL (§§4,6–10 read; §§1–3,5 skimmed) | "Accuracy ≠ security". CICIoT2023 "78 features" in its Table 12 is a conflation with CIC-IDS-2017 — use 46 attributes + 1 label per Neto 2023. |
| E9 | Ullah & Mahmoud 2020, IoTID20 original, DOI 10.1007/978-3-030-47358-7_52 | NO — Springer paywalled | — | DOI only | NOT READ | ResearchGate copy bot-blocked. RF 99.37% figure NOT verified — do not cite as the original's number. |
| E10 | Ferrag et al. 2022, Edge-IIoTset, IEEE Access 10:40281–40306 | YES | ferrag-2022-edge-iiotset.pdf (6,887,960 B, 26 pp) | ieeexplore.ieee.org/ielx7/6287639/9668973/09751703.pdf | PARTIAL (§§I,II,IV,VI,VII read; §III/§IV-B skimmed) | 61 features, 14 attacks. Centralised 15-class DNN 94.67%. Federated 15-class 93.37%; non-IID worst client 71.42%→91.74%. Binary acc conflicting in secondary sources (99.54% vs 99.99%) — do not cite either as settled. |
| E11 | Herzalla et al. 2023, TII-SSRC-23, arXiv:2310.10661 | YES | herzalla-2023-tii-ssrc-23.pdf (724,172 B, 17 pp) | arxiv.org/pdf/2310.10661 | FULL | 27.5 GB, 8 types, 32 subtypes. XGBoost binary F1 98.79; SVM F1 only 57.87 despite 99.84% acc. Deep SVDD AUROC 97.84. |

## Corrections to carry into the literature review (found while reading full text)

- QAFL author names were not captured from the MDPI header — do not cite authors until checked.
- BOSE's "82.21%" for Firouzi et al. is the RF with-feature-selection 50-class F1 (0.8221), not the original-features figure (0.8439; paper text rounds it to 0.8455).
- Al-Shibly is 8-class, not 50-class — its RF macro-F1 0.9389 is NOT comparable with BOSE's 88.43% 50-class figure.
- Mishra & Siva 2026 has no executed FL results — FedProx + VAE are future work; cite as pipeline + centralised baselines only.
- Hamdouchi: 97.80% is the NF-ToN-IoT-v2 model (DNN_R50_PROX_30); 99.87% is the NF-BoT-IoT-v2 model (CNN_R50_PROX_5).
- FedGATSage 0.827/0.800 are CIC-ToN-IoT only (NF-ToN-IoT FL is 0.786/0.619).
- Popoola: 94.91% is in-domain local F1; 29.19% is WN1→WN3 cross-network accuracy, not the same pair.
- Sarhan et al. 2022 (Big Data Research) contains no federated learning at all.
- Frontiers "CICIoT2023 = 78 features" was NOT located in the original — original says 46 attributes + 1 label; Reddy's Table 12 conflates it with CIC-IDS-2017.
- FedSTGCN multiclass discrepancy: main text 0.9214/0.9237 vs supplement 91.78%/92.01% — unresolved, use main-text numbers with caution.
- Bilal §5.3 cross-dataset results are prose-only (no per-pair table); "up to −30 pp" and "88–90% combined F1" are the citable figures.
- Albanbay Tables 7–8 numeric cells did not render in extraction; numbers reported are prose/abstract values.
- Ferrag binary accuracy is conflicting in secondary sources (99.54% vs 99.99%) — do not cite either as settled without the IEEE PDF.
- TACNet Table 9 p-values inconsistent with text (only accuracy significant); DIAD result is a 1.67M-row subsample, not the full ~19.5M flows.
- Firouzi: "50 attacks" vs 49 rows in Table 4; Table 8 BiLSTM/CNN–LSTM rows identical (copy-paste).
- DataSense sample counts differ per paper (Firouzi raw 1.82B packets; Obeten 30,030 @10 s; Al-Shibly 685,671; BOSE 431,739) — different window/release subsets; compare methods, not raw N.

## Per-group logs (detail)

- `ciciot2023/DOWNLOAD_LOG.md` — Group A detail
- `surveys/DOWNLOAD_LOG.md` — Group E detail
- `related-fl/GROUP-D-REPORT.md` — Group D detail
- Group B+C detail was merged into this file above (its original top-level log was replaced by this merged manifest).
