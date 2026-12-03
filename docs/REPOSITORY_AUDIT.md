# Repository audit

## Scope and branch state

This audit records the checkout as inspected on `main` (the framework was
merged from branch `research/colab-fl-ids-study` via PR #1, PR #2 and
PR #4).
The checkout was clean before implementation. Despite the request describing
an empty project folder, this branch is based on the existing repository and
contains its demo, dataset artifacts, notebooks, paper references, and
scripts. The new framework therefore lives in a separate `src/flids/`
package and new `configs/`/`docs/` paths. Existing files are retained unless
a directly related top-level entry point or document must be updated.

## Existing architecture

- `src/preprocess.py`: CSV/Parquet loading, fixed 28-column feature
  harmonization, seven-category label mapping, random stratified split,
  train-fitted imputation/scaling, and class weights.
- `src/models.py`: PyTorch MLP and Conv1D classifiers with a fixed two-logit
  output.
- `src/fed.py`: in-process FedAvg/FedProx simulation and macro-F1 validation.
- `src/metrics.py`: binary-classification metrics.
- `src/features.py`, `src/plots.py`: feature ranking/filtering and plotting
  helpers.
- `scripts/`: dataset-specific split builders; no experiment runner.
- `notebooks/`: three dataset profiling notebooks.
- `datasets/`: tracked processed splits for CICIoT2023, DIAD 2024 and
  DataSense (Parquet train/val/test), raw DataSense archives, and dataset
  notes. DIAD Flow is verified complete (127/132 CSVs, 27,809,999 rows;
  only the 5 broken TCP_Flood server copies are missing). The 3-way
  shared-feature intersection is EMPTY (measured from the real splits);
  the 2-dataset CICIoT2023+DIAD run works with 5 shared features.
  Edge-IIoTset is not staged; it is a backup / unseen-domain test only.
- `papers/`: literature PDFs and download/read logs.
- Root configuration and dependency list: `config.yaml`, `requirements.txt`.

No test suite or automated train/evaluate/report command was present at audit
time.

## Reusable components

- Existing PyTorch FedAvg and client-loop code provides a useful local
  simulation reference.
- Existing split builders and dataset notes preserve provenance and known
  dataset caveats.
- Parquet processing is already in use for large staged data.
- Existing plots and feature ranking can inform later presentation, but the
  new framework will use its own well-defined interfaces.

## Bugs, risks, and scientific gaps

- The preprocessing pipeline returns seven string classes, while both model
  heads emit two logits and the metrics API assumes binary integer labels.
- Its shared feature adapter fills absent features with zero. This can create
  artificial signals and does not establish semantic feature compatibility.
- Unknown attack labels fall through to `web_other`, hiding unreviewed labels.
- Existing binary metric helpers and FedAvg validation do not support the
  intended consistent per-client/per-dataset report schema.
- FedProx currently adds `mu * ||w-w_global||²`; the requested objective uses
  `(mu/2) * ||w-w_global||²`.
- Existing preprocessing makes random row splits and has no capture/session
  grouping, persisted fitted transformer, dataset fingerprint, or complete
  source manifest.
- Existing Fed training has no resumable checkpoints, mixed precision,
  resource telemetry, batch retry record, or experiment registry.
- The repository's staged CICIoT2023 data is an explicitly documented
  unofficial Hugging Face mirror. Edge-IIoTset is not present (backup
  only). DIAD Flow is verified complete; its raw CSVs' `Label` column is
  literally `NeedManualLabel` in every row, so DIAD labels must come from
  filenames — the framework's processed splits already carry the
  filename-derived harmonized `label`. Dataset-specific experiments must
  not be reported as completed until verified inputs are available.
- The pinned runtime environment and notebook execution have not yet been
  validated.

## Missing functionality

Configuration validation, runtime/device detection, robust acquisition and
manifest generation, dataset profiling/compatibility audit, leakage-safe
binary preprocessing, IID/non-IID client partitioning, local/centralized/
federated baselines, checkpoint resume, complete metrics, communication
accounting, resource monitoring, experiment orchestration, structured result
collection, report/plot generation, cloud notebooks, and tests.

## Migration plan

1. Keep the current `src/*.py`, dataset materials, and notebooks intact as the
   demo/provenance record.
2. Add the research implementation as an importable `src/flids/` package with
   focused data, training, federation, evaluation, runtime, and reporting
   modules.
3. Add validated research/dataset/experiment YAML configuration and a CLI that
   runs audit, prepare, train, evaluate, report, and all stages explicitly.
4. Require verified dataset adapters and compatible canonical features before
   cross-dataset experiments; accept local paths and avoid inventing protected
   or unavailable download URLs.
5. Add focused tests and a synthetic end-to-end smoke dataset so the framework
   can be verified without network access or real dataset claims.
6. Update the root README to distinguish the research framework from the
   retained demo and document data limitations.

## Preserve versus replace/refactor

Preserve the existing demo implementation, dataset notes/files, literature
materials, and profiling notebooks. Do not copy their outputs as new research
results. The new framework supersedes the demo's execution path for research;
it does not delete or silently alter the existing modules. New Colab/Kaggle
notebooks will call the same package and will not duplicate model code.
