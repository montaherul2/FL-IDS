# FL-IDS Research Progress — live tracker

Plan: `FL_RESEARCH_PLAN_2026-12-03.md` (10 steps). Decision B (semantic
mapping + full disclosure, user-delegated 3 Dec: "jeta best ota tmi naw").
Heavy training runs on Kaggle T4 (the notebooks run in the user's
open device browser, Muntahirul profile, FL-IDS account Chatgptgo20268 —
verified NOT the GovReport account montaherulislam). Paper, PDF and
analysis run in the sandbox. One training job at a time; single seed
first. User approved 3-4 days of background runtime; he is asleep,
work continues in the background. Judge by macro-F1, never accuracy
(DIAD train is 95.7% dos_ddos / 1.4% benign).

## How this tracker is kept current

This file is updated at every milestone — pilot done, trio done,
3-seed runs done, paper + PDFs done — and the GitHub copy is kept in
sync on the `research/progress-tracking` branch (PR to main; the user
merges PRs himself). The sandbox copy at
`~/workspace/flids-audit/FL_RESEARCH_PROGRESS.md` is the source of
truth; the GitHub copy is the same file, pushed after each update.
Statuses: DONE / IN PROGRESS / FAILED-then-resolved / PENDING /
BLOCKED (needs the user).

## Status table (updated 4 Dec 07:09 MST / 14:09 UTC)

| Step | Status | Evidence |
|---|---|---|
| 0. Plan + Decision B | DONE | `FL_RESEARCH_PLAN_2026-12-03.md`; Decision B taken 3 Dec ~13:30 MST |
| 1. Pilot, 2-dataset, 1 seed (CICIoT2023 + DIAD, 5 features) | DONE | Patched re-run COMPLETED on Kaggle T4 in 53.2 min (Run ID 20261203T215516Z-32f369f4; stage_train + stage_evaluate completed; failed_experiments.csv EMPTY). Test macro-F1 seed 42, verified from experiment_summary.csv in the sandbox: centralized 0.8439 / 0.5796; fedavg_iid 0.8476 / 0.5729; fedavg_non_iid 0.8422 / 0.5590; fedprox_non_iid 0.8414 / 0.5538; local 0.8416 / 0.5805 and 0.8401 / 0.5724; fedavg_dataset_based 0.4853 / 0.5202; cross-dataset 0.4964 / 0.4937. All outputs staged in sandbox `flids-audit/pilot-results/` (results.zip 12.1 MB, partial zip, 2 notebooks, patch diff — verified on disk). Drive "hi" upload FAILED (tool rejects files), but files reached the sandbox directly via browser downloads — NO user action needed |
| 2. DataSense mapping + audit validation | DONE | Audit 3 Dec ~13:47 MST: cross_dataset_compatible true, trio confirmed [ack_count, fin_count, rst_count, syn_count]; 21 tests pass; PR #12 |
| 3. Trio run, 1 seed | DONE | COMPLETED on Kaggle T4 in 67.5 min (Run ID 20261203T233432Z-c4595bfb; stage_train + stage_evaluate completed; failed_experiments EMPTY). Test macro-F1 seed 42, verified from experiment_summary.csv in the sandbox: centralized 0.8604 / 0.7338 / 0.6073 (CICIoT/DataSense/DIAD); fedavg_iid 0.8638 / 0.6715 / 0.6006; fedavg_non_iid 0.8540 / 0.6728 / 0.4964; fedprox_non_iid 0.8544 / 0.5816 / 0.4998; local 0.6220-0.8555 / 0.3534-0.6234 / 0.4151-0.5850; fedavg_dataset_based 0.1986 / 0.2977 / 0.5118; cross: DataSense→CICIoT 0.0154, DataSense→DIAD 0.1100, CICIoT→DataSense 0.3534, CICIoT→DIAD 0.4964, DIAD→CICIoT 0.4937, DIAD→DataSense 0.3458. COLLAPSE CONFIRMED from confusion files: cross CICIoT→DIAD, cross CICIoT→DataSense, fedavg_non_iid DIAD, local_client_2 DIAD + DataSense all predict class 1 for EVERY test example (recall 1.0, FPR 1.0) — so their identical macro-F1 values (0.4964 ×3, 0.3534 ×2) are real, not a metrics bug: any all-attack predictor gets metrics fixed by the test label distribution. Smoke test hung 9 min in PIL figure saving (KeyboardInterrupt; audit is the real prerequisite, proceeded). All outputs staged in sandbox `flids-audit/trio-results/` (results.zip 10.3 MB, notebook, patch diff — verified on disk) |
| 4. Trio vs control comparison | DONE | Report `flids-audit/comparison/COMPARISON_PILOT_VS_TRIO.md` (461 lines) + delta_table.csv (30 rows); all numbers recomputed from staged files. Headline: pooled methods slightly better in trio (centralized CICIoT +0.0165, DIAD +0.0277; fedavg_iid +0.0162/+0.0276) but confounded by ~20% more pooled data and the DIAD "gain" is a trap (centralized FPR 0.1362 → 0.7899). Dataset-as-client CICIoT 0.4853 → 0.1986 (−0.2867, recall 0.9168 → 0.2392); non-IID DIAD collapsed (0.5590 → 0.4964). Collapse CONFIRMED REAL: all 46 confusion files recounted, macro-F1 recomputed matches to 4 decimals; all-attack predictors (cross CICIoT→DIAD/DataSense, fedavg_non_iid DIAD, local_client_2 DIAD+DataSense predict 1 for every test example) get macro-F1 fixed by label distribution; pilot cross directions were ALREADY collapsed the same way. DataSense→CICIoT 0.0154 is the mirror (predicts benign for 96.4%). Mechanism: ~100–1000× window-vs-flow scale gap (DataSense syn_count mean 1,041/window vs DIAD 7.1, CICIoT 0.3/flow) + source-fitted scalers. Val anomalies: non-IID flips collapsed/sane regimes; dataset_based ends 0.3686 (r20) after peak 0.7260 (r11); driver is partition skew (client_2 81.7% of data, 99.2% attack; client_0 89.6% benign). HONEST GAPS: no per-round per-client metrics (causation inferred, not proven); per-round metric is pooled and hides DIAD collapse (pooled 0.8417 vs worst 0.4964); which checkpoint was evaluated is NOT recorded (test numbers consistent with round-20 but unproven). Conclusion: mapping works mechanically, pooled training unharmed, but name-based harmonisation does not transfer and dataset-as-client is worse than control — no positive transfer result; single-seed caveat (deltas <0.03 may not survive seeds 123/2026) |
| 5. Full 3-seed runs (pilot + trio, seeds 42/123/2026) | DONE | Run 1 (pilot 3-seed) DONE 4 Dec ~1:39 AM MST: train 2h 56m 29s (Run ID 20261204T054309Z-27236ead), failed_experiments EMPTY. Outputs verified on disk in sandbox `flids-audit/pilot-results/3seed/` (results.zip 20,614,389 B, notebook 258,448 B, patch diff 588 B). Pilot notebook saved as Kaggle Version #2 (Quick Save, 02:07 AM, Successful). Test macro-F1 mean ± std: centralized 0.8416±0.0026 / 0.5781±0.0028; fedavg_iid 0.8451±0.0021 / 0.5720±0.0013; fedavg_non_iid 0.8429±0.0008 / 0.5693±0.0091; fedprox 0.8434±0.0022 / 0.5636±0.0086; dataset_based 0.5041±0.0163 / 0.5240±0.0034; cross 0.4964±0.0000 / 0.4937±0.0001 (still collapsed: recall 1.0, FPR 1.0). Run 2 (trio 3-seed) first attempt KILLED ~2:53 AM by Kaggle's inactivity timer after 49 min (running train cell does NOT count as activity); /kaggle/working EMPTY. RE-RUN DONE 4 Dec ~6:30 AM MST: train 3h 24m 38s (Run ID 20261204T100615Z-07f65afa; audit Run ID 20261204T100457Z-cc638a1e), stage_train + stage_evaluate completed, failed_experiments EMPTY. Session kept alive by keep-alive edits (3:31/3:57/4:17/4:38/4:58/5:22/5:44/6:09/6:30 AM), no inactivity dialog. GITHUB_TOKEN secret added 3:27 AM (his fine-grained PAT, masked, attached, no restart needed). Outputs verified on disk in sandbox `flids-audit/trio-results/3seed/` (results.zip 23,815,892 B, notebook 265,861 B, patch diff 588 B). Trio notebook saved as Kaggle Version #2 (Quick Save, Successful). Test macro-F1 mean ± std (verified from experiment_summary.csv on disk, 30 rows, all seeds=3): centralized 0.8593±0.0014 / 0.7215±0.0325 / 0.6028±0.0040; fedavg_iid 0.8624±0.0016 / 0.6718±0.0014 / 0.6019±0.0012; fedavg_non_iid 0.8592±0.0057 / 0.6690±0.0052 / 0.5062±0.0170; fedprox 0.8570±0.0036 / 0.5883±0.0061 / 0.4974±0.0021; dataset_based 0.2318±0.0289 / 0.4173±0.1400 / 0.5081±0.0040; cross CICIoT→DIAD 0.4964±0.0000, DIAD→CICIoT 0.4937±0.0000 (reproduce Run 1 exactly), CICIoT→DataSense 0.3534, DataSense→CICIoT 0.0185±0.0053, DataSense→DIAD 0.1658±0.1842, DIAD→DataSense 0.3481±0.0039; local_client_0 0.7804±0.1374 / 0.6072±0.1950 / 0.5035±0.0921 (large seed variance). GPU quota 12:22/30 hrs USED at end. |
| 2. DataSense mapping + audit validation | DONE | Audit 3 Dec ~13:47 MST: cross_dataset_compatible true, trio confirmed [ack_count, fin_count, rst_count, syn_count]; 21 tests pass; PR #12 |
| 3. Trio run, 1 seed | PENDING | Waits on pilot (Step 1); runs from PR #12 branch on Kaggle |
| 4. Trio vs control comparison | PENDING | Waits on Steps 1 + 3 |
| 5. Full 3-seed runs (pilot + trio, seeds 42/123/2026) | PENDING | Waits on single-seed validation; Kaggle T4 |
| 6. Figures + tables (real runs only) | DONE | Pipeline in sandbox `flids-audit/figures-tables/` (flids_common.py, build_tables.py, build_figures.py, run_all.py + run_all.sh, README.md). Run on BOTH runs via `./run_all.sh`: pilot + trio verification both PASS (recomputed-from-confusion vs framework, tolerance 1e-4); outputs now 23 files (6 figures 300 dpi PNG incl. combined pilot-vs-trio bar chart, test/per-seed/val-series tables CSV+MD+LaTeX for both runs, delta table CSV+MD, verification JSON+MD, RUN_LOG.md). Tables carry FPR + per-class F1 next to macro-F1; no accuracy anywhere. Delta table (pilot → trio): centralized CICIoT +0.0177, DIAD +0.0247; fedavg_iid +0.0173/+0.0300; dataset_based CICIoT −0.2723 (attack recall 0.9106→0.2949); non_iid DIAD −0.0630; fedprox DIAD −0.0662; cross values reproduce exactly (delta 0.0000). 3-seed findings: both cross cells fully collapsed all 3 seeds (F1 benign 0.0000, FPR 1.0000); centralized DIAD macro-F1 trap (F1 benign 0.2164 in trio, FPR 0.7926); dataset-based near-collapsed; local client 1 on DIAD seed-dependent (FPR 0.4253±0.4719 pilot) and local_client_0 large seed variance in trio (DataSense ±0.1950). |
| 7. Full LaTeX paper (.tex + compiled PDF) | DONE | Paper in sandbox `flids-audit/paper/`: FL_IDS_paper.tex (708 lines, 37,012 B, IEEEtran, venue-agnostic) + FL_IDS_paper.pdf (9 pages, 1,818,615 B, pdflatex 3 passes, 0 errors, 0 overfull boxes, no undefined references) + PAPER_NOTES.md + figures/ (6 PNGs) + tables/ (pilot + trio .tex, byte-identical rows to generated tables; delta Table V hand-written from verified delta .md). Sections: Abstract, Introduction, Related Work, Datasets, Harmonisation, Methodology, Results, Discussion, Limitations, Conclusion, Appendix, References (12). Honest negative headline throughout; no accuracy; 'to the best of our knowledge'. Shams's NEXT_STEPS.md (PR #15) read via API and used as framing, cited as discussion draft [12]; its open R&D checks in Limitations. Two hand-computed numbers flagged for re-check in PAPER_NOTES: pooled-training growth 'roughly a quarter' (24.5%, comparison's '~20%' understated) and FedAvg-non-IID trio per-dataset test mean 0.6781. TODOs (need him): author list (only Montaherul + Shams listed; two other members unnamed), Shams affiliation placeholder + missing emails, venue none, SARA-SHS full text still unread, references [2]-[4] incomplete (Bilal/Odeh/DIAD audit titles+DOIs to verify), 'Berguiga et al.' full author list from PDF, class-weight per-client vs global unverified. Paper NOT on Overleaf yet — he asked 4 Dec 07:01 whether it is; awaiting his choice (either the Overleaf project is made in his browser or he uploads the files himself). |
| 8. Explanation PDF (whole work, A-to-Z) | DONE | Explanation in sandbox `flids-audit/explanation/`: explanation.tex (412 lines, 52,976 B) + explanation.pdf (18 pages, 1,233,553 B, pdflatex 3 passes, 0 errors, 0 overfull boxes) + EXPLANATION_NOTES.md + figures/ (3 PNGs: combined bar chart, trio collapse, trio val curves). All 8 required parts in order: project in 10 lines, datasets with links + quirks, every decision with WHY (Decision B, Kaggle T4, 3 seeds, macro-F1, class weights, convergence patch, keep-alive fix, GITHUB_TOKEN + Guardian), every run with numbers (pilot/trio 1-seed + both 3-seed runs incl. the two lost/killed first attempts, full 16-row pilot + 30-row trio + delta tables, macro-F1 + F1 benign + FPR, no accuracy), what results mean (pooled unharmed, cross fails all 6 directions, dataset-based worse, collapse mechanism, macro-F1 trap, seed variance), 8 honest gaps, reproduction (repo + PRs #11–#15, Kaggle notebooks Version #2, results branch cc4e4fa6, ./run_all.sh, paper + Guardian locations), what is left for him. Romanized Bangla summary at the start of every major section, first-person student voice. Same TODOs as the paper (author list, affiliation/emails, venue, SARA-SHS PDF, refs [2]-[4]); Guardian correctly noted as NOT used for the trio re-run (keep-alive was used instead). |
| 9. Everything pushed to GitHub | DONE (results + paper + explanation; PRs #11-#14 still open for him to merge) | 3-seed results + figures-tables uploaded 4 Dec ~13:46 UTC to branch `results/3seed-runs` (commit cc4e4fa6, 36 files, 46,906,507 B, verified). Paper + explanation uploaded 4 Dec ~14:09 UTC to the same branch (commit 41bb3a5e, parent cc4e4fa6, 17 files, 6,071,816 B, verified: tree 17/17 present, both PDFs size-match — paper 1,818,615, explanation 1,233,553). Branch now holds everything: results/pilot-3seed/, results/trio-3seed/, results/figures-tables/, results/paper/, results/explanation/, results/3seed-runs-README.md. No PR opened for results/3seed-runs (he opens/merges PRs himself). Tracker pushed as its own PR #13 (head 16ee0127). PR #11 + PR #12 open; PR #14 open, mergeable True (checked 13:46 UTC); PRs #11/#12/#13 mergeable null then (GitHub computing) — recheck before he merges. Main now 24d6eef1 (PR #15 merged 12:11:30Z). |
| Backup: PR #11 + #12 material in sandbox | DONE | Backup complete 3 Dec ~14:02 MST, verified on disk: 8 files (7 branch files + README) at `~/workspace/flids-audit/backup-pr11-pr12/` (100K total) |

## Done

- PR #5 merged 3 Dec 16:17:54 UTC (merge commit fa8ffa22; user merged
  it himself in the browser). DIAD labels fixed, trio restored, source
  priority website first → GitHub splits fallback.
- Pilot config audit passed (framework's own audit, real repo splits):
  cross_dataset_compatible true, exactly 5 shared features
  (ack_count, fin_count, flow_duration, rst_count, syn_count).
- Sandbox CPU timing measured (torch 2.8 CPU, ~12,500 ex/s):
  single-seed pilot ~2.7 h, full 3-seed pilot ~8 h. Kaggle T4
  estimated ~4x faster. 117.6M examples is PER seed (3-seed = 352.8M).
- PR #11 OPEN (branch `kaggle/pilot-2dataset`, head d75b4301, 2 commits,
  open, mergeable, clean; base main 3aea8345): configs/pilot-2dataset.yaml,
  notebooks/FL_IDS_Kaggle_Pilot.ipynb (10 cells), KAGGLE_GUIDE.md
  (11,915 B, run-book for the main agent). Config lists seeds
  [42, 123, 2026] — single seed pinned with
  `--set reproducibility.seeds=[42]`.
- PR #12 OPEN (branch `kaggle/trio-semantic-mapping`, head a40de35b,
  1 commit, open, mergeable, clean; base main 3aea8345): src/flids/data.py
  (mapping only), configs/datasets.yaml (DataSense note only),
  configs/pilot-trio.yaml, MAPPING.md. Audit on merged tree exit 0,
  compatible true, 21 tests pass. Honest catch: trio trains on flag
  counts ONLY (4 features) — CICIoT2023 has no packet-length/flow-IAT
  columns, flow_duration dropped (no DataSense timestamps in frozen
  splits). Zero file overlap with PR #11.
- PR #14 OPEN (branch `fix/federated-convergence-empty-slice`, commit
  d93a57f, open, mergeable, clean; base main 3aea8345): fixes the
  federated.py:215 crash — the convergence loop started at
  end=patience, so its first iteration called max(scores[:0]) = max([]).
  Fix: loop starts at patience+1 (one line + comment), no training
  logic changed. Verified: repro with the Kaggle 20-round score list
  crashes on old code, passes on new (rounds_to_convergence = 13);
  regression test added; full suite 29 passed. The Kaggle session patch
  is the same fix applied in-session; this PR is the repo copy.
- DataSense CANNOT train through the framework as-is, even alone at
  20% (canonicalize_frame raises DatasetError) — a "20% test on all
  three" only covers two datasets until the mapping work (Step 2) is
  used. 20% test measured: one FedAvg run ~9 min, full 2-dataset suite
  at 20% ~1 h (sandbox CPU).

## In progress

- Step 1 pilot on Kaggle: DONE 3 Dec ~16:00 MST (see status table).
  Patched re-run completed in 53.2 min (Run ID
  20261203T215516Z-32f369f4); stage_train + stage_evaluate completed;
  failed_experiments.csv empty; all outputs verified on disk in the
  sandbox at `flids-audit/pilot-results/` (results.zip 12.1 MB with
  tables/reports/figures/raw tree, partial zip 3.5 MB, both notebooks,
  patch diff). The session patch is byte-identical in effect to PR #14's
  fix. Kaggle notebook saved as Version #1 (Successful).
  Drive "hi" upload never worked — but the files reached the sandbox
  directly through the browser downloads, so the user does NOT need to
  drag anything into Drive.
- Step 3 trio run (PR #12 branch): next — starts on Kaggle once the
  browser tab is confirmed still open/signed in.
- Backup download of PR #11 + #12 branches into the sandbox: DONE
  3 Dec ~14:02 MST, verified on disk (8 files, 100K).
- This tracker itself: pushed to GitHub on branch
  `research/progress-tracking` (PR to main; verified URL + commit in
  FL_IDS_API_PUSH_STATUS.md).

## Failed, then resolved

- 3 Dec ~13:52 MST — Pilot run BLOCKED at pre-flight: the browser
  window had NO tabs open and nobody was signed in to Kaggle
  (Login / Sign Up shown). Pilot NOT started; nothing run, downloaded
  or changed; no account switched, nothing logged out.
- 3 Dec ~13:56 MST — RESOLVED: the user shared the signed-in Kaggle
  tab; account confirmed as Chatgptgo20268 — verified NOT the GovReport
  account (montaherulislam, from govreport-paper/log.md). Pilot
  restarted in that tab from the PR #11 branch, single seed 42.
- 3 Dec ~14:02 MST — Pilot FAILED in Kaggle: git LFS not available in
  the session, so the dataset splits were still 134-byte LFS pointers;
  the run was stopped before training (no training, no outputs).
  The browser also flagged the GitHub guide/notebook pages as failing
  its safety check and asked for explicit authorization. Fix ordered:
  install git-lfs, `git lfs pull`, verify split sizes, THEN re-run.
- 3 Dec ~14:25 MST (approx) — RESOLVED: LFS installed, pull verified
  (real parquet files), pytest 28 passed, smoke test passed, audit
  PASSED (T4, torch 2.8.0+cu128, 300,000 rows scanned per dataset).
  Training then ran 22 min and completed all 20 fedavg rounds.

## Failed — fix in progress

- 3 Dec ~14:48 MST — Pilot train stage FAILED on a code bug in PR #11,
  not the environment: after all 20 fedavg rounds (best val macro-F1
  0.6793, round 12), it crashed in src/flids/federated.py:215,
  ValueError: max() iterable argument is empty, in the convergence
  check (scores[:end-patience] is empty on the first iteration because
  the loop starts at end=patience). No test macro-F1, no metrics saved,
  no results zip. Fix: session-only patch (guard the empty slice) +
  re-run --stage all seed 42, partial outputs downloaded to Drive "hi"
  first; the same fix is being prepared as its own repo PR. The re-run
  is no longer PR #11 as-is — recorded honestly here and in the paper
  methods when results are used.

## Blocked — needs the user (not the agent)

- Merge PR #11 and PR #12 himself in the browser (either order; zero
  file overlap). Runs use the branches meanwhile.
- SARA-SHS full PDF via his university email (needed before the
  novelty claim is finalised — they already ran this trio in FL,
  F1 98.29–99.19%).
- Venue choice + submission (not decided, not the agent's call).

## Log

- 3 Dec ~13:28 MST — User instructed the FULL FL research to run in
  the sandbox, background, however long it takes.
- 3 Dec ~13:30 MST — Plan first, then work (his instruction): pilot +
  trio work stopped; full plan written at
  `FL_RESEARCH_PLAN_2026-12-03.md`.
- 3 Dec ~13:38 MST — Plan approved (3-4 days OK); work started.
- 3 Dec ~13:41 MST — REDIRECT: heavy training moves OFF the sandbox
  and ONTO Kaggle T4 (his decision, for speed). Sandbox keeps light
  work only. Nothing was training on the sandbox to stop.
- 3 Dec ~13:46 MST — EXECUTION CHANGE: he opens Kaggle in his own
  browser (Muntahirul profile) and the notebooks run there via
  the device browser — he does NOT run them himself. KAGGLE_GUIDE.md
  rewritten as the agent run-book (commit d75b4301, PR #11).
- 3 Dec ~13:47 MST — Step 2 done (mapping + audit validation).
- 3 Dec ~13:48 MST — PR #12 pushed (mapping + trio config).
- 3 Dec ~13:50 MST — PR #11 + PR #12 both open and mergeable;
  main at 3aea8345 (Shams merged PR #10).
- 3 Dec ~13:52 MST — Pilot BLOCKED at pre-flight (no tab, nobody
  signed in to Kaggle). See "Failed, then resolved".
- 3 Dec ~13:54 MST — User tapped "backup hishebe namiye rakho":
  backup download of both PR branches started (in progress).
- 3 Dec ~13:56 MST — RESOLVED: signed-in tab shared (Chatgptgo20268);
  pilot restarted on Kaggle, single seed, PR #11 branch.
- 3 Dec ~14:01 MST — User: track EVERYTHING (done / in progress /
  failed) in the sandbox AND on GitHub. This tracker rewritten
  fully current and pushed to GitHub (branch
  research/progress-tracking).
- 3 Dec ~14:02 MST — Backup DONE (8 files, verified on disk). Pilot
  FAILED in Kaggle (git LFS missing — splits still pointers; stopped
  before training) + browser safety-check authorization given;
  LFS fix ordered first, then re-run.
- 3 Dec ~14:03 MST — Tracker updated with the LFS failure + fix;
  pilot resumed with the fix in progress; no training yet, no outputs
  yet; user asleep.
- 3 Dec ~14:48 MST — Pilot train stage ran 22 min, fedavg 20/20 rounds
  (best val macro-F1 0.6793, round 12), then FAILED on a code bug in
  federated.py:215 (max() empty in convergence check) — no test
  numbers, no metrics saved. Decision: session patch + re-run (partials
  to Drive "hi" first); repo fix PR being prepared. Tracker updated;
  user asleep.
- 3 Dec ~14:52 MST — Drive upload snag: partial outputs (3.5 MB zip +
  68 KB notebook) are downloaded in the browser, but Drive "hi" upload
  fails (file ID not granted to the task; no file-input element found).
  Decision: re-run first, retry upload after (drag-and-drop); files are
  safe on his PC, nothing lost.
- 3 Dec ~14:55 MST — PR #14 opened (repo fix for the convergence
  crash, verified, 29 tests pass). Pilot re-run still in progress on
  Kaggle; user asleep.
- 3 Dec ~16:00 MST — PILOT DONE: patched re-run completed (53.2 min,
  Run ID 20261203T215516Z-32f369f4, failed_experiments empty). Test
  macro-F1 seed 42 verified from the files in the sandbox (see status
  table). All outputs staged in `flids-audit/pilot-results/`. Drive
  upload never worked — files arrived via browser downloads instead, so
  no user action needed. Next: trio run (PR #12).
- 3 Dec ~18:09 MST — COMPARISON DONE (Step 4, sandbox only): report at
  `flids-audit/comparison/COMPARISON_PILOT_VS_TRIO.md` + delta_table.csv.
  Real finding is NEGATIVE: mapping works mechanically, pooled training
  unharmed, but name-based harmonisation does not transfer (all cross
  directions fail) and dataset-as-client is worse than the control
  (CICIoT 0.4853 → 0.1986). Collapse confirmed real from recounting all
  46 confusion files; DIAD "improvement" is a trap (FPR 0.1362 →
  0.7899). Honest gaps recorded: no per-round per-client metrics, pooled
  validation hides the collapse, evaluated checkpoint not recorded.
  3-seed runs still in progress on Kaggle.
- 3 Dec ~19:32 MST — BROWSER DOWN (not the runs): the browser became
  unreachable ~6:55pm MST for ~37 min (chrome_unavailable, then
  session_admission_failed); the 3-seed task failed at 7:32pm. Kaggle
  itself is fine: pilot 3-seed train started 6:19pm, last seen running
  normally 6:50pm, expected finish ~9:00–9:30pm MST; trio 3-seed not
  started. Resume plan: when the browser is back, download Run 1
  outputs, then Run 2. GPU quota at last sight 04:47/30 hrs used.
  Browser accepted the resume ~7:34pm.
- 3 Dec ~21:35 MST — RESUME FAILED (no browser): the resume sent ~7:34pm
  waited 2 HOURS in the queue and never started — at 9:35pm NO browser
  windows are open (likely his PC slept/off). Pilot 3-seed probably
  finished on Kaggle by itself (~9:00–9:30pm) but outputs NOT downloaded
  yet; trio 3-seed not started. BLOCKED until his browser/PC is back
  with the Kaggle tab open — then download Run 1 outputs, then Run 2.
- 3 Dec ~22:23 MST — RUN 1 LOST, RE-RUNNING: pilot 3-seed session ended
  mid-training (unknown point between 6:50pm last-seen-running and
  10:19pm); /kaggle/working empty, no outputs — only the notebook draft
  survived (saved to sandbox, verified: clone/setup/audit done, train
  never executed). Cause unknown; correlates with the browser being
  unreachable 6:55pm + the resume waiting 2h in the queue. Decision
  (his retry rule + finish-all-work instruction): re-run Run 1 from
  scratch in the same tab t1, fresh T4 session, ~3h; then Run 2.
  Browser is back (he shared the tab 10:18pm).
- 3 Dec ~23:25 MST — RUN 1 RE-RUN STATUS CHECK: train started 10:43pm
  (Run ID 20261204T054155Z-8fe00477), 42 min in, NO seed visibly
  finished — output shows only header + repeated CUBLAS warnings, no
  seed/round progress lines, no errors. No results yet. Expected total
  ~3h (prior estimate) → finish ~1:43am MST. GPU quota 06:33/30 hrs
  USED. Browser task monitoring the cell every ~20–30 min; on finish,
  download all outputs, then Run 2 trio 3-seed.
- 4 Dec ~00:46 MST — RUN 1 RE-RUN STATUS CHECK 2: train 2h 03m in, one
  fedavg experiment had reached round 13/20 by 12:30am (rounds ~24s
  each), still no seed finished, no errors. No results yet. Expected
  finish ~1:43am MST, roughly 1h left (estimate, not measured). GPU
  quota 07:54/30 hrs USED. Monitoring continues.
- 4 Dec ~01:49 MST — RUN 1 (pilot 3-seed) DONE: train 2h 56m 29s,
  finished ~1:39am (Run ID 20261204T054309Z-27236ead), failed_experiments
  EMPTY. Outputs verified on disk (results.zip 20,614,389 B, 297
  entries). Test macro-F1 mean ± std, 3 seeds: centralized 0.8416 /
  0.5781; fedavg_iid 0.8451 / 0.5720; fedavg_non_iid 0.8429 / 0.5693;
  fedprox 0.8434 / 0.5636; dataset_based 0.5041 / 0.5240; cross 0.4964 /
  0.4937 (still collapsed, recall 1.0, FPR 1.0). Single-seed story
  holds. GPU quota 08:57/30 hrs USED. Run 2 (trio 3-seed) STARTING in
  same tab t1 (~3.5h expected).
- 4 Dec ~02:12 MST — PILOT VERSION 2 SAVED + RUN 2 TRAINING: pilot
  notebook saved as Kaggle Version #2 (Quick Save, 02:07am, Successful)
  — the 3-seed run is now a version, not just a file. Run 2 setup done
  (clone 11.7s, LFS all 3 datasets verified, pytest 28 passed, audit
  27.1s, audit Run ID 20261204T090329Z-c0b69e2f); train started 2:04am,
  expected finish ~5:30–5:45am. GPU quota 09:12/30 hrs USED.
  Monitoring continues; on finish, download all outputs + Quick Save
  the trio notebook version.
- 4 Dec ~02:55 MST — RUN 2 KILLED BY INACTIVITY, RE-RUNNING: Kaggle
  killed the trio session at ~2:53am for inactivity after 49 min of
  training — a running train cell does NOT count as activity, only real
  user edits do; passive monitoring did not count either. /kaggle/working
  EMPTY, nothing survived, no seed had visibly finished. Same failure
  mode as the first pilot run. Decision (retry rule + finish-all-work):
  re-run from scratch in the fresh session, this time with a real
  notebook edit every ~25 min to keep the session alive + click
  "Continue editing" the moment any inactivity dialog appears. Train
  expected ~3.5h.
- 4 Dec ~03:28 MST — GITHUB_TOKEN SECRET ADDED + RUN 2 RE-RUN
  TRAINING: his fine-grained PAT added as Kaggle Secret `GITHUB_TOKEN`
  in the trio notebook (value masked, attached to the session, no
  restart needed) — Kaggle Guardian can now be used for future runs.
  Token was typed only into the secret field, nowhere else. Trio
  re-run train started 3:06am, ~21 min in at 3:27am, expected finish
  ~6:30–6:45am. Monitoring continues with keep-alive edits.
- 4 Dec ~03:46 MST — RUN 2 RE-RUN STATUS CHECK: train 40 min in,
  session alive (keep-alive edits 3:06 + 3:31am, no inactivity dialog),
  no errors, no progress lines yet. Audit Run ID for the re-run:
  20261204T100457Z-cc638a1e. GPU quota 10:24/30 hrs USED. Monitoring
  continues.
- 4 Dec ~07:09 MST — STEP 9 DONE (ALL PUSHED): paper + explanation
  on GitHub, branch `results/3seed-runs` commit 41bb3a5e (17 files,
  verified: both PDFs size-match). ALL 9 PLAN STEPS DONE except the
  items that need him: merge PRs #11–#14, SARA-SHS PDF, author list,
  venue + submission, Overleaf decision (he said he will tell me
  after my work finishes — it has now).
- 4 Dec ~07:07 MST — STEP 8 DONE (EXPLANATION PDF): explanation.tex
  (412 lines) + PDF (18 pages, 0 errors, 0 overfull boxes) in sandbox
  `flids-audit/explanation/`. Bangla summary per section, all 8 parts,
  same TODOs as paper. GitHub push of paper + explanation (Step 9) now
  running to branch results/3seed-runs.
- 4 Dec ~07:01 MST — STEP 7 DONE (PAPER): FL_IDS_paper.tex (708 lines)
  + PDF (9 pages, 0 errors, 0 overfull boxes) in sandbox
  `flids-audit/paper/`. NEXT_STEPS.md used as framing, cited as [12].
  TODOs need him: author list, Shams affiliation/emails, venue,
  SARA-SHS PDF, refs [2]-[4] details. NOT on Overleaf yet — he asked
  whether it is; awaiting his choice.
- 4 Dec ~06:46 MST — RESULTS + FIGURES-TABLES ON GITHUB: branch
  `results/3seed-runs` (commit cc4e4fa6, 36 files, 46,906,507 B, plain
  blobs, no LFS), verified on GitHub (tree 36/36, both zips size-match).
  Main moved: PR #15 'paper/automated-benchmark' (Shams) merged 4 Dec
  12:11:30Z, main now 24d6eef1. PR #14 still mergeable True; PRs
  #11/#12/#13 mergeable null (GitHub computing) — recheck before merge.
  Next: Step 7 LaTeX paper, Step 8 explanation PDF.
- 4 Dec ~06:42 MST — RUN 2 DONE + STEP 5 DONE + STEP 6 DONE: trio re-run
  train finished ~6:30am (3h 24m 38s, Run ID 20261204T100615Z-07f65afa),
  failed_experiments EMPTY, all 3 outputs downloaded via browser
  downloads (results.zip 23,815,892 B, notebook 265,861 B, patch 588 B)
  and staged + verified on disk in sandbox `flids-audit/trio-results/3seed/`
  (experiment_summary.csv read directly: all 30 rows match the browser
  report; stage_evaluate completed). Trio notebook saved as Kaggle
  Version #2 (Quick Save, Successful). Figures-tables pipeline run on
  BOTH runs: pilot + trio verification PASS, delta table + combined bar
  chart done. GitHub upload of both runs' results + figures-tables in
  progress (branch results/3seed-runs). Next: Step 7 LaTeX paper, Step 8
  explanation PDF, Step 9 GitHub push of everything.
- 4 Dec ~05:31 MST — STEP 6 PIPELINE BUILT + VERIFIED ON RUN 1:
  figures-tables pipeline in sandbox `flids-audit/figures-tables/`
  (loaders, build_tables.py, build_figures.py, run_all.py/sh, README).
  11 pilot outputs (3 figures 300 dpi PNG, tables CSV+MD+LaTeX,
  verification JSON+MD). All 8 verification checks PASS, max |diff|
  ~1e-16; every known number reproduced exactly. New 3-seed findings:
  cross cells fully collapsed all 3 seeds (F1 benign 0.0000, FPR
  1.0000); centralized DIAD F1 benign only 0.2068 (macro-F1 trap);
  dataset-based near-collapsed; local client 1 on DIAD seed-dependent
  (FPR 0.4253±0.4719). When Run 2 lands: extract to
  `trio-results/3seed/extracted`, then `./run_all.sh` regenerates all
  incl. delta table + combined chart.
- 3 Dec ~20:40 MST — 3-seed table builder ready in the sandbox
  (`flids-audit/three_seed/build_three_seed_tables.py` + README):
  recomputes mean +/- std from per-seed rows, carries FPR next to
  macro-F1, recomputes macro-F1 from confusion files, writes the
  pilot-vs-trio delta table + a LaTeX snippet. Self-tested on the
  single-seed pilot + trio: deltas reproduce the comparison exactly
  (centralized CICIoT +0.0165, DIAD +0.0277, dataset-as-client CICIoT
  -0.2867); 46 confusion files, 0 macro-F1 mismatches, 8 collapsed
  all-one-class predictors flagged. No new Kaggle outputs yet — pilot
  3-seed not due until ~9:00–9:30pm MST; device browser still
  unreachable from the sandbox, hourly pulses will check.
