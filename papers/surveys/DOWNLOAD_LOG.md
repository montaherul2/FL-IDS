# Group E — Surveys / Background — Download & Reading Log

Folder: `~/workspace/fl-ids-papers/surveys/` (survey / background / dataset-original papers)
Date: 2 Dec 2026. All PDFs obtained only from open-access sources (publisher OA PDFs,
arXiv, Frontiers/MDPI open access, ResearchSquare preprint, journal OA download endpoints).
No paywall bypass, no sci-hub, no logins. Where a PDF could not be obtained, the DOI is
recorded and the paper is NOT claimed as downloaded or read.

Status key — card status: FULL = read cover-to-cover (all sections; tables/figures reviewed);
PARTIAL = PDF downloaded and read in the sections listed, with the exact gap stated;
NOT DOWNLOADED = no PDF obtained, not read (secondary-source facts only, flagged as such).

## Summary table

| # | Paper | Downloaded | Size | Pages | Source URL used | Read | Card status |
|---|-------|-----------|------|-------|-----------------|------|-------------|
| E1 | Cantone, Marrocco & Bria 2024, "On the Cross-Dataset Generalization of Machine Learning for Network Intrusion Detection", J Inf Secur Appl (arXiv:2402.10974) | YES | 1,776,626 B | 23 | https://arxiv.org/pdf/2402.10974 | FULL (all sections; §3.1–3.2 dataset tables scanned) | FULL |
| E2 | Hakim, Uddin & Anich 2026, "Cross-Domain Generalization Failure in Lightweight Intrusion Detection Models for IIoT Networks" (arXiv:2607.00553) | YES | 371,140 B | 17 | https://arxiv.org/pdf/2607.00553 | FULL (all sections incl. Tables 1–4, Figs 1–3) | FULL |
| E3 | Nguyen & Alazab 2025 (Tom et al.), "Survey of Federated Learning for Cyber Threat Intelligence in Industrial IoT", Future Internet 17(9):409 | YES | 709,842 B | 25 | https://www.mdpi.com/1999-5903/17/9/409/pdf | PARTIAL — §3 (FL review + aggregation synthesis), §4 (applications), §5 (future directions), §6 (conclusions) read in full; §1 (intro/method, 154 studies) and §2 (CTI background) skimmed via abstract only | PARTIAL (reason: §1–2 background not read line-by-line) |
| E4 | Sharmin, Uddin, Xiang & Chen 2026, "A systematic literature review on federated cyber-attack detection for edge intelligence", Computer Science Review 61:100965, DOI 10.1016/j.cosrev.2026.100965 | NO | — | — | DOI: https://doi.org/10.1016/j.cosrev.2026.100965 (PII S1574013726000730) | NOT READ | NOT DOWNLOADED (reason: paper is open access CC BY 4.0 / hybrid, but ScienceDirect returned a bot-block page from this environment and the Elsevier content API returned RATE_LIMIT_EXCEEDED on every attempt, including after long cooldowns; no Deakin-repository or other open mirror was found via Unpaywall / OpenAlex / Semantic Scholar / Europe PMC / web search) |
| E5 | Babatola 2026, "Federated Learning for Distributed Cyber Threat Detection: A Systematic Review of Architectures, Applications, and Open Challenges", ResearchSquare DOI 10.21203/rs.3.rs-10329464/v1 | YES | 396,308 B | 16 | https://www.researchsquare.com/article/rs-10329464/latest.pdf | FULL (all sections §1–8; reference list scanned) | FULL |
| E6 | Nur 2026, "Feasible design or validated practice? Unpacking the operational readiness of federated learning in industrial IoT", J Eng High Technol 2(2), DOI 10.55942/jeht.v2i2.2368 | YES | 1,263,579 B | 27 | https://journal.privietlab.org/download.php?id=14373 | PARTIAL — §3 (method), §5 (evidence synthesis), §6 (quantitative synthesis), §7 (discussion), §8 (conclusion) read in full; §4 (bibliometric findings) and §2 (conceptual framework) skimmed via abstract/highlights only | PARTIAL (reason: §4 bibliometric detail and §2 framework not read line-by-line) |
| E7 | Tiwari, Mungi & Tahiliani 2026, "Federated Learning and Explainable Artificial Intelligence for Intrusion Detection in IoT Networks: A Review", IJSART 12(7) | YES | 628,635 B | 8 | https://ijsart.com/public/storage/paper/pdf_2/IJSARTV12I7105793.pdf?view=1 | FULL (all sections incl. Tables I–II, Fig. 7) | FULL |
| E8 | Reddy & Kumar 2026, "A dataset-centric review of IoT and IIoT intrusion detection: realism, evaluation biases, and future research directions", Front Big Data 9:1878260 | YES | 1,371,622 B | 27 | https://www.frontiersin.org/journals/big-data/articles/10.3389/fdata.2026.1878260/pdf | PARTIAL — §4 (method), §6 (dataset catalogue), §7 (comparative analysis), §8 (gaps), §9 (future), §10 (conclusion) read in full; §1–3 (intro/background/related work) and §5 (taxonomy detail) skimmed | PARTIAL (reason: §1–3 background and §5 taxonomy detail not read line-by-line) |
| E9 | Ullah & Mahmoud 2020, "A Scheme for Generating a Dataset for Anomalous Activity Detection in IoT Networks" (IoTID20 original), DOI 10.1007/978-3-030-47358-7_52 | NO | — | — | DOI: https://doi.org/10.1007/978-3-030-47358-7_52 | NOT READ | NOT DOWNLOADED (reason: Springer chapter is paywalled/closed access per Unpaywall, OpenAlex and Semantic Scholar; the ResearchGate open copy exists at researchgate.net/publication/341169837 but ResearchGate returned "Temporarily Unavailable" (bot-block) HTML on every attempt from this environment; no Wayback snapshot, no CORE/Europe PMC copy found) |
| E10 | Ferrag, Friha, Hamouda, Maglaras & Janicke 2022, "Edge-IIoTset: A New Comprehensive Realistic Cyber Security Dataset of IoT and IIoT Applications for Centralized and Federated Learning", IEEE Access 10:40281–40306, DOI 10.1109/ACCESS.2022.3165809 | YES | 6,887,960 B | 26 | https://ieeexplore.ieee.org/ielx7/6287639/9668973/09751703.pdf (IEEE Access open-access PDF; first attempt with a wrong arnumber returned an unrelated conference title page and was discarded and re-fetched) | PARTIAL — §I (intro), §II (related datasets), §IV (dataset description: phases, 61 features, 14 attacks), §VI (evaluation: centralised + federated), §VII (conclusion) read; §III testbed layer-by-layer detail and §IV-B per-attack descriptions skimmed | PARTIAL (reason: §III layer detail and §IV-B attack catalogue skimmed, not read line-by-line) |
| E11 | Herzalla, Lunardi & Andreoni Lopez 2023, "TII-SSRC-23 Dataset: Typological Exploration of Diverse Traffic Patterns for Intrusion Detection" (arXiv:2310.10661; IEEE Access 11:118577–118594) | YES | 724,172 B | 17 | https://arxiv.org/pdf/2310.10661 | FULL (all sections §I–VI; appendix tables scanned) | FULL |

Downloaded: 9 of 11. Not downloaded: E4, E9 (both recorded with DOI above).

## Primary-dataset notes (multi-dataset papers)

- E1 Cantone 2024 — enterprise NIDS datasets (CIC-IDS-2017, CSE-CIC-IDS2018, LycoS-IDS2017, LycoS-Unicas-IDS2018). Background paper; no trio dataset.
- E2 Hakim 2026 — primary: Edge-IIoTset (training domain); also Gotham 2025 and WUSTL-IIoT-2021 (targets).
- E3 Nguyen & Alazab 2025 — survey covering many datasets incl. Edge-IIoTset, CIC-IoT2023, TII-SSRC-23; background survey, no single primary dataset.
- E5 Babatola 2026 — general FL-IDS survey (enterprise, IoT, industrial, vehicular); no single primary dataset.
- E6 Nur 2026 — primary: Edge-IIoTset (most-named dataset, 10/50 core abstracts); also ToN_IoT, CIC-IoT2023, TII-SSRC-23 (Bilal et al. 2026 cross-dataset study).
- E7 Tiwari 2026 — primary: CIC-IoT2023 (emphasis dataset); also Edge-IIoTset, TII-SSRC-23, NSL-KDD, CICIDS2017, N-BaIoT, Bot-IoT, TON_IoT.
- E8 Reddy & Kumar 2026 — dataset review covering all three trio datasets (Edge-IIoTset, CIC-IoT2023, IoTID20, TII-SSRC-23) plus others.
- E10 Ferrag 2022 — Edge-IIoTset original dataset paper.
- E11 Herzalla 2023 — TII-SSRC-23 original dataset paper.

## Key method + results per paper actually read

### E1 — Cantone et al. 2024 (FULL)
Method: 4 classifiers (LDA, Decision Tree, Random Forest, XGBoost) on 4 enterprise datasets
(CIC-IDS-2017, CSE-CIC-IDS2018, LycoS-IDS2017, new LycoS-Unicas-IDS2018 — a corrected
CSE-CIC-IDS2018); 1,728 experiments incl. binary + single-attack settings; metrics MCC / F1 /
AUROC; mRMR feature selection and KDE/PCA visualisation of feature space.
Results: within-dataset mean MCC 94.63% vs cross-dataset mean MCC 29.35% — near-perfect
in-domain, near chance across datasets. Worst pair LycoS17→LycoS18 MCC 10.83%; best
CIC18→CIC17 MCC 40.24%. 9/16 within-dataset runs MCC > 99.6%. Simplest model (LDA) did
best cross-dataset (60.41% MCC, LycoS18→LycoS17). With mRMR features: within MCC 83.86%
vs cross 14.91%; one feature alone gives within-dataset MCC 69.7% (accuracy 91.22%) — attacks
are so homogeneous that a few features identify them in one dataset but not another. Visualisation
shows most attacks are single repeated instances (e.g. DoS Slowhttptest: only 56 distinct instances
among 105,550 LycoS18 samples); only DoS Slowloris has a similar distribution in both datasets
(cross-dataset drop 38.93% vs 84.36% average for other attacks). Related-work numbers cited:
Verkerken et al. unsupervised cross-dataset AUROC drop avg 30.45%; autoencoders cross-dataset
AUROC 61.08% vs 96.62% within; Popoola et al. FL improved cross-dataset F1 (centralised
94.91% within on NF-ToN-IoT-v2 → 78.96% / 29.19% / 62.83% cross-dataset).

### E2 — Hakim et al. 2026 (FULL)
Method: 4 lightweight models (DecisionTree depth 10; SmallMLP 16→16→8→2; Small1DCNN;
SmallLSTM hidden 16) trained once on Edge-IIoTset using a 16-dim common schema (4 TCP flag
bits + port-bucket one-hots + protocol one-hots; raw ports coarsened to none/well-known/registered/
dynamic buckets) and tested zero-shot on Gotham 2025 and WUSTL-IIoT-2021, under both
balanced and natural class distributions; SHAP explainability; HopSkipJump adversarial test;
few-shot fine-tuning (0/1/5/10/25% of target data); 5-seed validation + McNemar tests.
Results: in-domain F1 0.971–0.972 for all four models; cross-domain (natural distribution) F1
collapses to 0.18–0.28 on Gotham and 0.09–0.13 on WUSTL-IIoT-2021 (no model keeps >29% of
in-domain F1). Port-bucket shortcut persists after coarsening: top-5 features are all port buckets
(83% of importance for DT, 73% for MLP); dst_port_none occurs in 40.5% of source attack traffic
vs 0.42% (Gotham) and 0.09% (WUSTL) — 96× and 435×. Balanced evaluation reverses which
target looks harder (DT: WUSTL 0.530 vs Gotham 0.171 balanced; 0.134 vs 0.180 natural).
Few-shot recovery is architecture-dependent: DT 0.170→0.638 at 25% (14,805 samples); SmallLSTM
peaks 0.585 at 5% then declines to 0.429; SmallMLP only 0.289 at 25%; Small1DCNN never recovers.
Adversarial robustness is unrelated to generalisation: MLP/LSTM accuracy drops 0.88 under
HopSkipJump (to 0.06) vs 0.44–0.45 for DT/1DCNN. Models are 4.7–7.9 KB, 0.11–0.40 ms/sample.

### E3 — Nguyen & Alazab 2025 (PARTIAL — §3–6 read; §1–2 skimmed)
Method: survey/taxonomy of FL for cyber threat intelligence in IIoT, built from 154 primary
studies; FL classified by partition (HFL/VFL/FTL), architecture (centralised/decentralised/
hierarchical), orchestration (edge–cloud/hierarchical/decentralised); 12 aggregation strategies
compared; empirical synthesis of aggregation trade-offs; applications mapped (malware, IDS,
phishing/spam, botnet, trust, anomaly detection).
Results (synthesised, Table 6 — values compiled from multiple benchmark studies, not one
experiment): FedAvg 91% IID / 75% non-IID accuracy; FedProx 89%/78%; Krum 87%/77%;
ClippedAvg 88%/80%; Multi-Krum 85%/79%. FedAvg drops ~15% under non-IID; weighted
aggregation +10% accuracy; ClippedAvg +8% robustness at +5% compute; differential privacy
−7% accuracy; adversarial aggregation up to +12% resilience. FL models reach ~90% accuracy IID
but can drop ~20% under non-IID. Case studies: FELIDS (Friha et al.), FLDID (Verma et al.),
Popoola et al. zero-day botnet detection; poisoning/backdoor/adaptive-adversary threat taxonomy
with defences (Krum, Multi-Krum, ClippedAvg, DP, SMPC, blockchain trust).

### E4 — Sharmin et al. 2026 (NOT DOWNLOADED, NOT READ)
No PDF obtained (see table). Facts below are from the published abstract / secondary summaries
only, NOT from reading the paper — do not treat as verified against the full text.
Per abstract/secondary sources: PRISMA systematic review of federated cyber-attack detection
for edge intelligence; 1,334 records screened → 131 primary studies (2020–July 2025) across ACM,
IEEE, Web of Science, Scopus, ScienceDirect; seven thematic areas; 85.5% of studies struggle with
non-IID data; only 10.7% pair experiments with theoretical analysis; CIC-IDS-2017 and NSL-KDD
still account for ~a third of evaluations; largest theme security/trust management (24 studies),
then multi-domain FL (22). DOI: 10.1016/j.cosrev.2026.100965.

### E5 — Babatola 2026 (FULL)
Method: PRISMA-inspired systematic review (Scopus, IEEE Xplore, ACM DL, ScienceDirect,
2017–mid-2025) of FL for distributed cyber threat detection across enterprise, IoT, industrial and
vehicular domains; qualitative synthesis only (no meta-analysis; Table 1 gives no screening counts).
Taxonomy of 4 architectures (centralised-server, hierarchical, decentralised/P2P, blockchain-assisted)
and aggregation methods (FedAvg, FedProx, Byzantine-tolerant, FL Detector, federated forest).
Results: field has moved from feasibility demos to architecturally diverse proposals; hierarchical
and blockchain-assisted designs favoured in trust-sensitive/latency-critical industrial and vehicular
settings, lightweight centralised designs in consumer IoT; non-IID data is the principal obstacle to
convergence; robust aggregation beats plain FedAvg under poisoning but costs extra compute and
can hurt accuracy under benign non-IID conditions (legitimate updates resemble anomalies);
evaluation rests on a few legacy datasets (NSL-KDD, CICIDS2017, Bot-IoT) artificially partitioned
to simulate clients; no standardised federation-aware benchmark exists. Cited evidence: DeepFed
(Li et al. 2021) approached centralised accuracy on industrial CPS data; Mothukuri et al. (2021)
federated GRU IoT anomaly detection comparable to centralised baseline.

### E6 — Nur 2026 (PARTIAL — §3, §5–8 read; §4, §2 skimmed)
Method: evidence audit, not a narrative review. PRISMA 2020/PRISMA-S protocol; OpenAIRE
Graph + Crossref search (18 Jul 2026, cutoff 15 Jul 2026), 2022–2026; 114 journal articles
bibliometric corpus, 50 core studies, 6 full texts technically appraised on 8 domains; primary
estimand = matched macro-F1 difference vs FedAvg on same data/clients/split/model/rounds;
28 matched contrasts extracted; pooling abandoned (too few families, incompatible outcomes,
no usable variances) → structured quantitative synthesis (SWiM).
Results: field grew 5 articles (2022) → 45 (partial 2026). Only 6% of core abstracts mention a test
on a new device/site/domain/period; 26% mention non-IID; 4% a macro/per-class metric; 4% DP
parameters; 2% a hardware testbed; 0% a threat model. Median gain of proximal/normalised
aggregation over FedAvg on in-distribution splits: +1.0 F1 point (range −0.9 to +3.0; 23 settings,
16 from one single-run study); on the only chronological hold-out FedAvg beat FedProx by 1.9 and
FedAdam by 3.4 points. Distribution shift costs 2–30 points — every shift contrast exceeded the
median aggregator gain, temporal/cross-environment contrasts by an order of magnitude
(e.g. cross-dataset up to −30 macro-F1, Bilal et al. 2026; temporal block −19.5 points, FedAvg
0.787 vs >0.96 development). Privacy rested on data locality in 5/6 full texts; no inference attack
tested anywhere. Costs mostly estimated, never energy measured on hardware; only one study
measured latency on edge hardware (120–180 ms/sample, Raspberry Pi 4). Conclusion: FL-IDS
for IIoT is a feasible design, not yet a validated deployment practice.

### E7 — Tiwari et al. 2026 (FULL)
Method: review of 32 studies (2009–2025; IEEE Xplore, ScienceDirect, SpringerLink, ACM,
MDPI, arXiv) spanning deep-learning IDS, federated IDS, XAI IDS and combined FL+XAI;
taxonomy of IDS/FL/XAI; 7 benchmark datasets catalogued with CIC-IoT2023 emphasis;
cross-study comparison table of reported results.
Results: hybrid CNN–LSTM sets the accuracy ceiling on CIC-IoT2023 — Gueriani et al. 98.42%
accuracy / 98.57% F1; Susilo et al. AE–LSTM–CNN 99.15% accuracy / 99.19% F1 on a
class-balanced subset. Federated detectors sit within ~1 percentage point of centralised
(Albanbay et al. federated CNN/BiLSTM ~99% on CIC-IoT2023; DÏoT 95.6% TPR, sub-second
latency, no false alarms). Combined FL+XAI is young and split in two tiers: Fatema et al. federated
ANN + SHAP on CIC-IoT2023 (4 clients) 88.2% test accuracy; a 2025 IEEE Access study with
lightweight federated DNN + SHAP/LIME on Edge-IIoTset, CIC-IoT2023 and TII-SSRC-23
reaches 97.2–98.0% multiclass. No published system yet pairs federated dual explainability with a
hybrid CNN–LSTM backbone — the paper's identified gap. CIC-IoT2023 as stated here: 105 real
devices, 33 attacks in 7 families, 46.69M flows, "47 features" (note: the original Neto et al. paper
states 46 attributes + 1 label, so "47 features" conflates the label column — see E8 note). Original
CICIoT2023 baselines fall to ~70% F1 on fine-grained multiclass.

### E8 — Reddy & Kumar 2026 (PARTIAL — §4, §6–10 read; §1–3, §5 skimmed)
Method: PRISMA dataset-centric systematic review (Scopus, WoS, IEEE Xplore, ScienceDirect,
SpringerLink, ACM DL; 2016–2026; search Jan–Mar 2026); 202 records → 178 screened →
110 full-text → 91 studies included (Figure 4 says 88 — internal inconsistency in the paper).
Dataset taxonomy (domain, traffic representation, protocol, attack realism, learning
appropriateness) + realism/bias scoring + cross-dataset comparison tables.
Results: "accuracy ≠ security" — near-perfect accuracies are dataset-driven: BoT-IoT-type
datasets yield ~99% because of extreme imbalance, repetitive attacks and clean benign/malicious
separation; SWAT/WADI report only 85–92% because attacks are subtle and process-coupled.
Table 12 feature counts: Edge-IIoTset 61, ToN_IoT n/s, X-IIoTID 68, WUSTL-IIoT-2021 41–48,
CICAPT-IIoT 32, BoT-IoT 46, N-BaIoT 115, IoT-23 23, IoTID20 83, MQTT-IoT ~67,
CIC-IDS-2017 78, UNSW-NB15 49, NSL-KDD 41, CIC-DDoS2019 88. Table 13: reported
accuracies cluster 95–100% (e.g. Edge-IIoTset 99.97–99.99%, IoTID20 99.60%, CICIoT2023
99.61% per Almahaqeri et al. 2026). Gaps (§8): no 0-day/adaptive attacks, encryption blindness,
no federated-ready datasets, no temporal evolution, no explainability annotations, single-dataset
evaluation, no standardised evaluation protocol.
CICIoT2023 "78 features" CHECK (requested verification): the figure DOES appear in this
paper — Table 12 lists a row "CIC-IoT23 (Maniriho et al., 2020): 78 features, ~5 million flows"
and §6.2.6 repeats the Maniriho et al. 2020 attribution. That attribution is wrong: the CICIoT2023
dataset paper is Neto et al. 2023 (Sensors 23(13):5941), not Maniriho et al. 2020, and the original
states 46 attributes + 1 label (47 columns) and 46.69M flows. The "78" is the CIC-IDS-2017
feature count, which appears as 78 in the same Table 12 — i.e. Reddy & Kumar's "78 features"
for CICIoT2023 looks like a conflation/error, not a finding from the original dataset paper.
Recommendation: do NOT use 78 for CICIoT2023; use 46 attributes + 1 label (47 columns)
per Neto et al. 2023.

### E9 — Ullah & Mahmoud 2020 (NOT DOWNLOADED, NOT READ)
No PDF obtained (see table). Facts below are from the search-indexed text of the ResearchGate
copy and the authors' conference slides only, NOT from reading the paper — do not treat as
verified against the full text.
Per those secondary sources: IoTID20 built from the IEEE DataPort "IoT Network Intrusion
Dataset" pcaps via CICFlowMeter; smart-home testbed (SKT NGU + EZVIZ Wi-Fi camera as
victims; laptops/tablets/smartphones as attackers); 83 network features + 3 label features
(binary/category/sub-category); the paper text itself says "80 network features" in one place and
"83 network features" in another (internal inconsistency in the original); class distribution:
Normal 40,073; DoS-SynFlooding 59,391; Mirai-UDP 183,554; Mirai-BruteForce 121,181;
Mirai-HTTP 55,818; Mirai-ACK 55,124; MITM-ARP 35,377; Scan-HostPort 22,192; Scan-OS 53,073
(≈625,783 instances); 12 correlated features listed (correlation ≥0.70 removal). The frequently
quoted "RF 99.37%" figure was NOT verified in any text seen — it must NOT be cited as the
original paper's own number. Dataset site: https://sites.google.com/view/iot-network-intrusion-dataset

### E10 — Ferrag et al. 2022 (PARTIAL — §I, §II, §IV, §VI, §VII read; §III layer detail, §IV-B skimmed)
Method: dataset paper. Seven-layer testbed (cloud, NFV, blockchain/Hyperledger Sawtooth, fog,
SDN/ONOS, edge, IoT/IIoT perception; >10 IoT device types + Modbus IIoT); traffic captured
21 Nov 2021–10 Jan 2022; Zeek + TShark extraction; 61 features selected with high correlation
from 1,176 found features; 14 attacks in 5 threat categories (DoS/DDoS, information gathering,
MITM, injection, malware); 10-step processing pipeline incl. SMOTE for minority classes;
evaluated with DT/RF/SVM/KNN/DNN, centralised and federated (FedAvg), 2-/6-/15-class.
Results: centralised binary (2-class): RF/SVM/KNN/DNN 99.99%, DT 99.98% accuracy.
15-class: DNN best 94.67%; DT 67.11%, RF 80.83%, SVM 77.61%, KNN 79.18%. 6-class: DNN
96.01%; DT 77.90%, RF 82.90%, SVM 85.62%, KNN 83.39%. DNN is a shallow net with only
47 trainable parameters. Per-class precision/recall vary sharply (e.g. DNN: MITM 100% precision,
DDoS 99% recall; RF: Injection only 67% precision; Upload attack recall 51% for RF).
Federated (FedAvg): 2-class global accuracy 100% by round 10 (IID, k=5/10/15); 6-class 95.99%
(IID, k=10, round 10); 15-class 93.37% (IID, k=15, round 10); non-IID worst client can start at
71.42% (15-class, k=15) and recover to 91.74% by round 10. Federated ≈ centralised performance.

### E11 — Herzalla et al. 2023 (FULL)
Method: dataset paper. TII-SSRC-23: 27.5 GB PCAP + CSV; 8 traffic types, 32 subtypes
(6 benign, 26 malicious); benign = audio/video/text/background traffic (VLC streaming with 10
modulated parameters; 1 h captures); malicious = DoS (86% of malicious flows), information
gathering (12%), Mirai botnet (1%), brute-force (1%); 5-node testbed (2 Ubuntu laptops + 3
embedded CM4-class devices, BATMAN mesh; low/mid/high interference at 38.4/69.7/154 Mbps);
79 features via CICFlowMeter-style extraction; feature-importance analysis (RF/XGBoost/Extra
Trees); supervised + unsupervised baselines, 3 runs each, macro-F1 / AUROC / AUC-PR.
Results: supervised binary (benign vs malicious): XGBoost F1 98.79 (AUROC 100), Extra Trees
98.60, RF 98.01, DT 96.87, MLP 89.48, SVM 57.87 (accuracy 99.84% — accuracy hides the F1 gap).
Multiclass traffic types: XGBoost F1 97.31; subtypes: Extra Trees best F1 93.36, XGBoost 92.73,
MLP 78.41, SVM 80.57. Unsupervised (OOD) anomaly detection: Deep SVDD AUROC 97.84,
F1 99.83 (99th-percentile threshold); OC-SVM AUROC 96.64, F1 73.41; LOF AUROC 92.35,
F1 2.45; KDE AUROC 64.19, F1 77.3; Isolation Forest AUROC 58.21, F1 1.54. Top features:
FWD Init Win, FWD Max Pkt Len, FWD Header Len, Std Idle Time, Max Pkt Len.
Dataset: https://kaggle.com/datasets/daniaherzalla/tii-ssrc-23

## Failed-download attempts log (for the record)
- E4 Sharmin: ScienceDirect pdfft (with and without session cookies) → bot-block HTML;
  linkinghub.elsevier.com/retrieve/pii/S1574013726000730 → HTML interstitial; Elsevier content
  API (api.elsevier.com/content/article/pii/S1574013726000730?view=FULL&httpAccept=application/pdf)
  → RATE_LIMIT_EXCEEDED on 3 attempts spread over ~40 min. Unpaywall: is_oa=true, hybrid,
  no PDF URL. OpenAlex/Semantic Scholar: OA but pdf_url null (points at DOI only). Europe PMC:
  no record. No Deakin DRO copy found.
- E9 Ullah: ResearchGate direct PDF link (3 attempts, different UAs) → "Temporarily Unavailable"
  HTML (RG bot-block); Semantic Scholar openAccessPdf status CLOSED; Unpaywall is_oa=false;
  OpenAlex no OA location; Wayback Machine: no snapshots of the RG PDF or the Springer page;
  CORE search page → HTTP 403. Springer chapter itself is subscription content.
- E10 Ferrag: first attempt used wrong arnumber (9743543) and fetched an unrelated 2022 IT
  conference title page — discarded, re-fetched from the correct IEEE Access PDF
  (ielx7/6287639/9668973/09751703.pdf, DOI 10.1109/ACCESS.2022.3165809).
- E2 Hakim: arXiv ID 2607.00553 resolved on first try (v1, 1 Jul 2026).

## Files in this folder
- babatola-2026-fl-ids-review.pdf (396,308 B, 16 pp)
- cantone-2024-cross-dataset-ids.pdf (1,776,626 B, 23 pp)
- ferrag-2022-edge-iiotset.pdf (6,887,960 B, 26 pp)
- hakim-2026-cross-domain-generalization-failure.pdf (371,140 B, 17 pp)
- herzalla-2023-tii-ssrc-23.pdf (724,172 B, 17 pp)
- nguyen-alazab-2025-fl-cti-survey.pdf (709,842 B, 25 pp)
- nur-2026-fedavg-evidence-audit.pdf (1,263,579 B, 27 pp)
- reddy-kumar-2026-dataset-centric-iot-iiot-review.pdf (1,371,622 B, 27 pp)
- tiwari-2026-fl-xai-ids-review.pdf (628,635 B, 8 pp)
- DOWNLOAD_LOG.md (this file)
- No datasets are included in this folder or in this log's scope (datasets are zipped separately).
