# Methodology

## Research question

The framework supports a comparative study of how client-data heterogeneity
affects binary IDS performance and cross-dataset generalization. A defensible
paper question is whether federated optimization remains useful when client
class proportions or dataset environments differ, measured by macro-F1,
attack recall, FPR, and per-dataset metrics. The dataset pairing alone is not
a verified novelty claim.

## Data and labels

The configured sources are the trio CICIoT2023, CIC IoT-DIAD 2024 and
DataSense (all enabled; ONE person runs all three in ONE federated
run, dataset_based partition, 3 clients). Edge-IIoTset is a backup /
unseen-domain test only, not a trio member. Data-source priority is
website first, GitHub fallback (see `source_priority` in
configs/research.yaml): the official website is tried first, but
direct download from Kaggle/Colab/a VM usually fails for the CIC
browse pages, so in practice the repo's processed splits are what
runs. DataSense is enabled but the 3-way shared-feature intersection
is EMPTY (measured from the real splits — raw and canonical
intersections are both 0; see docs/DATASET_AUDIT.md), so the
compatibility gate refuses the 3-dataset run until the harmonisation
decision is made. The 2-dataset CICIoT2023+DIAD run works today with
5 shared features. Dataset-specific label candidates, benign values,
attack values, and numeric labels are stored in
`configs/datasets.yaml` and merged into the research configuration. Unknown
labels cause an error by default. A mapping report records the resolved source
label and counts. Check those mappings against the dataset release before
training; change them explicitly if the publisher's version differs. The
CICIoT2023 CSV layout used here has class-specific parent directories instead
of an in-file label column. Its parent directory is used as the source label,
with `Benign_Final` mapped to benign and explicitly configured attack classes
mapped to attack.

DIAD label warning: the raw DIAD CSVs' `Label` column is literally
`NeedManualLabel` in every row, so it carries no label information at
all; DIAD labels come from filenames. The processed splits in this repo
already carry the filename-derived harmonized `label`, and the config
lists `label` first for that reason. Never read a DIAD `Label` column
as a label, and never let a loader fall back to it silently.

The pipeline uses explicitly mapped canonical features, removes known
identifier-like fields, rejects missing canonical feature definitions, and
does not zero-fill features absent from a dataset. Multiple-dataset runs
require manually confirmed shared feature names and matching inferred types.
This is only a gate for manual semantic review, not an automatic assertion of
equivalence.

## Splits and preprocessing

For each dataset and seed, the default proportions are 70% train, 10%
validation, and 20% test. The splits shipped in this repo
(`datasets/<name>/processed/train|validation|test.parquet`) are frozen
stratified 70/10/20 splits and are loaded verbatim: the loader detects
them and does not re-split, so the held-out test set stays held out.
If the source files provide at least three groups, the implementation
attempts a source-file group split and verifies that all splits contain
both labels; otherwise it uses a stratified random-row split. The actual
method and class counts are saved. Duplicate feature/label rows
are removed before splitting by default.

Numeric values are median-imputed and standardized; categorical fields are
most-frequent-imputed and one-hot encoded. Each dataset's transformer is fit
only on that dataset's training split and reused for its validation and test
data. For cross-dataset evaluation, a source-fitted transformer is applied to
the target test split. Unknown categorical values are ignored by the encoder.
No test set is used to fit an imputer, scaler, or encoder.

The current preparation implementation loads complete inputs and transformed
arrays into RAM. Large files can be profiled in chunks, but full out-of-core
training is not implemented. Use an appropriately sized runtime; any
development sample must be explicitly configured and disclosed.

## Models and baselines

All learned comparisons use the same configurable two-logit MLP and feature
schema. The primary configuration uses hidden widths `[128, 64]`, ReLU
activations, and dropout `0.2`. Baselines include:

- Centralized training on the concatenated training partitions.
- Independent local models trained on the configured Dirichlet client
  partitions.
- FedAvg with IID and Dirichlet partitions.
- FedProx with Dirichlet partitions and configured `mu`.
- A dataset-based partition when multiple datasets are enabled.

The configured central and local epoch counts are 40. Federated runs use 20
rounds of 2 local epochs; with full client participation, this matches 40
local data passes per client. Record deviations from the configuration.
Validation data are used for federated round evaluation; final metrics use
held-out test splits.

## Federated algorithms

FedAvg computes a sample-count-weighted mean of client model states. FedProx
adds `(mu / 2) * ||w - w_global||^2` to the local objective. All clients are
simulated in one process; this does not establish realistic network,
fault-tolerance, or privacy behavior.

Communication is estimated as one complete model-state download and upload
per participating client per round. It excludes transport headers,
compression, optimizer state, and retransmission.

## Metrics

The positive class is attack (`1`) and the negative class is benign (`0`).
Macro-F1 is computed across both classes with fixed labels `[0, 1]`, including
when a test partition misses a class. Attack recall is `TP / (TP + FN)`.
FPR is `FP / (FP + TN)`. Undefined FPR/FNR/AUC metrics are recorded as null
where denominators or both labels are unavailable. Report mean and standard
deviation across seeds rather than selecting the best seed.

## Interpretation limits

These are flow-feature classification experiments, not packet inspection or
live-network detection. Wireshark and Packet Tracer are not needed unless the
research question is explicitly changed to packet capture or network
emulation. Do not interpret aggregate metrics as evidence of deployment
readiness, security, privacy, or performance on an unseen network.
