# FL-IDS paper — notes (Step 7, 4 Dec 2026)

## What was built

- `FL_IDS_paper.tex` (37,012 B) — venue-agnostic IEEE conference paper
  (IEEEtran, `conference` option), 9 pages compiled.
- `FL_IDS_paper.pdf` (1,818,615 B) — compiled with pdflatex (3 passes),
  9 pages, 0 errors, 0 overfull boxes, no undefined references.
  TeX Live was installed on the sandbox for this (apt: texlive-latex-base,
  -recommended, -extra, -fonts-recommended, -publishers).
- `figures/` — all 6 PNG figures (300 dpi) copied from
  `../figures-tables/outputs/`.
- `tables/` — the two generated test tables. ONLY the float wrapper was
  changed (`table` -> `table*`, added `\footnotesize` +
  `\setlength{\tabcolsep}{3pt}`) so they fit the two-column layout;
  verified with `diff` that every data row is byte-identical to the
  generated files. The delta table (Table V) has no generated .tex, so
  it was written by hand from the verified `table_delta_pilot_vs_trio.md`
  (4-decimal values, same numbers).

## What was used (sources, all read)

- `FL_RESEARCH_PLAN_2026-12-03.md` (10-step plan, Decision B).
- `FL_RESEARCH_PROGRESS.md` (tracker — all verified 3-seed numbers).
- `comparison/COMPARISON_PILOT_VS_TRIO.md` (single-seed comparison:
  collapse proof, macro-F1 trap, honest gaps, val anomalies).
- `figures-tables/outputs/` (verified tables + figures; pilot + trio
  verification both PASS; delta table).
- `HARMONISATION_DECISION_2026-12-03.md` + `backup-pr11-pr12/.../MAPPING.md`
  (mapping table, window-vs-flow disclosure, scale-gap means).
- `docs/NEXT_STEPS.md` on main (Shams's discussion draft, PR #15) — read
  via GitHub API. It is a DRAFT for discussion, not a decision, and the
  paper does not contradict it. Its candidate claim (harmonisation, not
  label heterogeneity, is the bottleneck; window aggregates cannot map to
  per-flow features without a representation-level change) matches what
  the 3-seed data shows, so the paper uses that framing and cites the
  draft as [12]. Its R&D checks that are still open are listed in the
  paper's Limitations (leakage/random-row splits; native-vs-shared
  comparison not done; class weights per-client vs global unverified;
  Edge-IIoTset not used). Its "no real-dataset results yet" statement is
  now stale — both 3-seed runs are done.
- Trio run `config.yaml` (from the extracted results) for hyperparameters:
  MLP [128, 64], dropout 0.2, lr 0.001, batch 128, 20 rounds, 2 local
  epochs, centralized 40 epochs, FedProx mu 0.01, Dirichlet alpha 0.5,
  class weighting on.

## Numbers — where they come from

Every number in the paper comes from the verified 3-seed tables
(`table_test_3seed_pilot/trio.md`, `table_delta_pilot_vs_trio.md`) or
from the comparison report. Two values were computed by hand from those
tables and are flagged here so they can be re-checked:
- Pooled-training growth "roughly a quarter": DataSense added 102,856
  training rows to a pool of ~419,000 (pilot Dirichlet partitions
  358,554 + 60,446). The comparison report says "~20%"; the recomputed
  figure is 24.5%, so the paper says "roughly a quarter".
- Per-dataset test mean for FedAvg-non-IID trio: (0.8592 + 0.6690 +
  0.5062) / 3 = 0.6781 (used in the pooled-validation discussion).
- Partition skew figures (client 2: 81.7% of data, 99.2% attack;
  client 0: 89.6% benign) are from the seed-42 trio partitions, and
  the paper says so.

## TODOs before submission (needs the user)

1. **Author list.** Two other team members' names are not recorded
   anywhere I could read. The paper lists Montaherul Islam (first) and
   Mohammad Shamsuddoha Shams (second) only. The final author list
   needs Montaherul's confirmation — do NOT submit with this block
   until he confirms it.
2. **Shams's affiliation.** Listed under IIUC as a placeholder in the
   author block; needs confirmation. Author emails are also missing
   (marked TODO in the .tex).
3. **Venue.** NONE chosen. The paper is venue-agnostic IEEE conference
   format; page limit and template tweaks come after the venue choice.
4. **SARA-SHS full text.** Paywalled; not read in full. The novelty
   framing rests on its abstract/metadata. Get the PDF via university
   email and re-check the claim before submission.
5. **Citations to verify.** References [2] Bilal et al. (Scientific
   Reports 2026), [3] Odeh et al. (2026), [4] DIAD protocol audit
   (IIETA 2026) have minimal entries (author/journal/year only) with
   `% TODO` comments in the .tex — titles and DOIs still need
   verification. Do not invent them.
6. **Class weights.** The paper states class weighting is on (true in
   config) but flags as a limitation that per-client vs global
   computation was not verified.
7. **"Berguiga et al."** for SARA-SHS: the reference lists the first
   author surname from the tracker; full author list should be
   completed from the PDF once obtained.

## Decisions made while writing

- All 6 figures are used in the main text: combined bars + pilot bars
  + trio val curves + trio collapse + pilot collapse; pilot val curves
  in the Discussion (stability contrast). (4 Dec: the two pilot-only
  figures were moved out of the appendix into the main text; the
  appendix was removed. Fig. 5 trio collapse at 0.52 textwidth and
  Fig. 6 pilot collapse back to figure* at 0.68 textwidth, both
  [htbp], with a FloatBarrier before the bibliography so no figure
  floats past the references. Page 8 holds both collapse figures,
  page 9 the references.)
- The claim in the Introduction/Discussion follows the NEXT_STEPS
  draft's candidate claim because the data supports it; the paper
  does not present the draft as a decision.
- Voice: student voice, first-person plural, plain hedging ("as far
  as we could see"), no formulaic AI transitions. No accuracy anywhere.
- No GitHub push was made (per task); files live only in the sandbox
  at `~/workspace/flids-audit/paper/`.

## How to recompile

```
cd ~/workspace/flids-audit/paper
pdflatex -interaction=nonstopmode FL_IDS_paper.tex   # run 3 times
```

Requires pdflatex + IEEEtran.cls + booktabs (installed on this sandbox
via apt; see above). The .tex compiles from `paper/` alone (figures +
tables are copied in).
