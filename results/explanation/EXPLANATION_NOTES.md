# FL-IDS explanation PDF — notes (Step 8, 4 Dec 2026)

## What was built

- `explanation.tex` (about 700 lines) — single-column article class,
  11pt, with Romanized Bangla summaries at the start of every major
  section, verified tables (pilot 3-seed, trio 3-seed, pilot→trio
  delta) and 3 figures from `../figures-tables/outputs/`.
- `explanation.pdf` — **18 pages**, 1,233,553 B. Compiled with
  pdflatex (3 passes): **0 errors, 0 overfull boxes, no undefined
  references**. TeX Live was already on the sandbox (installed for
  the Step 7 paper). Tables were wrapped in `\resizebox` so they fit;
  long run IDs / branch names use `\path` and long URLs use `xurl`
  so nothing sticks out of the margin.
- `figures/` — 3 PNG figures copied from `../figures-tables/outputs/`:
  combined pilot-vs-trio bar chart, trio collapse figure, trio
  validation curves.
- Pages 1, 8 and 12 were visually checked (title + Bangla summaries,
  pilot table, combined bar chart) — all render cleanly.

## Length

18 pages — slightly above the 12–16 target. The extra pages are the
three full tables (16 + 30 + 16 rows) and the three figures. Nothing
was cut to hit the target, since the task asked for every run's
numbers in full.

## What was used (sources, all read)

- `FL_RESEARCH_PLAN_2026-12-03.md` (10-step plan, Decision B).
- `FL_RESEARCH_PROGRESS.md` (tracker — all verified run facts).
- `comparison/COMPARISON_PILOT_VS_TRIO.md` (single-seed comparison:
  collapse proof, macro-F1 trap, val anomalies, honest gaps).
- `figures-tables/outputs/` (verified 3-seed tables + delta table +
  verification reports; pilot + trio verification both PASS).
- `paper/FL_IDS_paper.tex` + `paper/PAPER_NOTES.md` (references,
  links, TODOs, the two hand-computed numbers).
- `HARMONISATION_DECISION_2026-12-03.md` + `backup-pr11-pr12/.../MAPPING.md`
  (mapping table, window-vs-flow disclosure, scale-gap means).
- `backup-pr11-pr12/` configs (pilot-2dataset.yaml, pilot-trio.yaml)
  for hyperparameters and the data-source priority.

## Numbers — where they come from

Every number comes from the verified 3-seed tables
(`table_test_3seed_pilot/trio.md`, `table_delta_pilot_vs_trio.md`),
the single-seed comparison report, or the tracker. No number was
invented. Two values are carried over from the paper's flagged
hand-computed numbers (see `paper/PAPER_NOTES.md`): pooled-training
growth "roughly a quarter" (24.5%) and the FedAvg-non-IID trio
per-dataset test mean 0.6781 — both flagged for re-check there, and
not re-derived here.

## TODOs / things I could not verify (not invented)

1. Same TODOs as the paper (see `paper/PAPER_NOTES.md`): author list
   (two team members unnamed), Shams affiliation placeholder +
   missing emails, venue none, SARA-SHS full text unread, refs
   [2]–[4] (Bilal / Odeh / DIAD audit) titles + DOIs unverified,
   "Berguiga et al." full author list, class weights per-client vs
   global unverified.
2. The checkpoint question (which checkpoint was evaluated) is
   described as an open gap, with the post-hoc re-evaluation noted
   as possible but not done.
3. The Kaggle Guardian was not used for the trio re-run itself
   (keep-alive fix was used instead); the document says so plainly.
4. No GitHub push was made (per task); files live only in the
   sandbox at `~/workspace/flids-audit/explanation/`.

## How to recompile

```
cd ~/workspace/flids-audit/explanation
pdflatex -interaction=nonstopmode explanation.tex   # run 3 times
```

Requires pdflatex + booktabs + xurl (installed on this sandbox).
The .tex compiles from `explanation/` alone (figures are copied in).
