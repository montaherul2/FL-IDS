# Next steps — discussion draft (not a decision)

Status: **draft for discussion with teammate**, 4 Dec 2026.
Nothing here is committed. The goal is to make the choices explicit so we can
argue about them with evidence instead of vibes.

## Where we actually are

- Framework/tests: `python -m pytest -q` → 28 passed. Pipeline works on synthetic data.
- Real processed splits exist: 1,117,191 rows total, ~385 MB Parquet:
  - CICIoT2023: 210,000 / 30,000 / 60,000 (train/val/test)
  - DIAD 2024: 210,000 / 30,000 / 60,000
  - DataSense 2025: 159,033 / 22,719 / 45,439
- No real-dataset results yet: `results/` does not exist. No scores, no tables.
- 3-way shared feature intersection is EMPTY. Pairwise CICIoT+DIAD has 5 usable
  features. The compatibility gate refuses the 3-dataset run — that is correct
  behavior, not a bug.
- All three datasets come from the CIC/UNB ecosystem with overlapping attack
  families. We do **not** have three independent domains.

## The core decision

What is the paper's one claim? Candidate:

> Column-level feature harmonisation, not label heterogeneity, is the bottleneck
> in cross-silo federated intrusion detection: forcing a shared schema costs
> measurable attack recall, and window-aggregate datasets cannot be mapped to
> per-flow features without a representation-level change.

Why this one: it is supported by data we already have, it is testable, and it
does not require claiming novelty we cannot defend (SARA-SHS already used this
trio in FL). Alternative claims should be written down and compared before we
choose.

## Options on the table

| Option | Scope | Time | Risk |
|---|---|---|---|
| A. Per-dataset FL benchmark only | 3 datasets × centralized/local/FedAvg-IID/FedAvg-Dirichlet/FedProx × 3 seeds | ~1 week | Safe, but "just a benchmark" — need a venue that accepts it |
| B. A + harmonisation-cost study | A + native vs 5-shared-feature comparison + DataSense incompatibility analysis | ~1–2 weeks | Best value for effort; recommended default |
| C. A/B + adapter-based multi-dataset model | Per-dataset input adapters → shared head, trained jointly | +2–4 weeks | Real novelty, real ablation burden |
| D. Self-supervised pretraining across datasets | Masked/contrastive pretrain on native features, then FL fine-tune | 2–3 months | High risk, probably a separate paper |

Also under discussion: add Edge-IIoTset as a genuinely different testbed
(unseen-domain row only, not a fourth client in a shared-feature run). Requires
checking its licence, label mapping and feature schema first.

## R&D checks before we commit

Each check should end with a written decision, not just a number.

1. **Leakage.** The frozen splits are random-row. Are there near-duplicate
   flows across train/test? Can we rebuild time/session-ordered splits from the
   staged data? If not, we scope the claim to "random-row protocol" and say it
   loudly. This is the single biggest scientific risk.
2. **Sampling.** DIAD raw is ~28M rows; we train on 300k (~1%). Run a sample-size
   curve (e.g. 50k / 150k / 300k on one dataset). If metrics are still moving at
   300k, report it as a sampled benchmark or use full data for final numbers.
3. **Harmonisation cost.** On CICIoT+DIAD, compare native features vs the 5
   shared features under the same protocol. This is the headline number for B.
4. **Domain shift, measured not assumed.** Quantify how different the three
   datasets actually are (classifier two-sample test, MMD, or baseline gap).
   We should not write "heterogeneous domains" without evidence.
5. **Class imbalance.** DIAD train is ~95.7% DoS. Verify class weights are
   computed per client, not globally across concatenated clients. Report PR-AUC
   and attack recall, not accuracy.
6. **Compute pilot.** Time one small real run before choosing a platform.

## Compute options

- **Kaggle free GPU:** already wired up, fastest way to get first real numbers.
- **Modal (~$20 credit):** only if Kaggle session limits bite. Buys one-command
  reproducibility; needs a ~50-line wrapper. Do not pay before measuring runtime.
- **Two idle lab PCs:** free, but ops cost. Use one as a batch box with `tmux`
  and run seeds in parallel. Do **not** build a two-node distributed cluster for
  a small MLP — no scientific upside.

Decision rule: measure first, then pick the cheapest platform that finishes a
full 3-seed run without babysitting.

## If we go with B, minimum experiment list

1. `python scripts/run_paper.py --quick` — pipeline check on real data.
2. Full 3-seed per-dataset benchmark on Kaggle/Modal.
3. Native vs 5-shared-feature comparison on CICIoT+DIAD.
4. DataSense feature-semantics write-up (why window aggregates ≠ per-flow).
5. Only then write the paper draft. No claims before the tables exist.

## Open questions for teammate

- Conference name, deadline, main track or workshop, page limit?
- Do the lab PCs have GPUs?
- Can we get Edge-IIoTset without another registration fight?
- Who owns data provenance / the dataset audit write-up?
- Is there a scope we are willing to cut to hit the deadline?

## Notes on files

- `docs/DATASET_AUDIT.md` — provenance, labels, feature compatibility evidence.
- `docs/EXPERIMENTS.md` — existing protocol and the paper-run commands.
- `configs/paper.yaml` — per-dataset benchmark config, already written.
- This document is a scratch plan; update it when a decision is actually made.
