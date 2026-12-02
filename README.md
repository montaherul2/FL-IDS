# FL-IDS

Federated Learning Intrusion Detection System (FL-IDS) for IoT / IIoT networks.

## Overview

FL-IDS trains intrusion-detection models collaboratively across multiple
sites / datasets without pooling raw traffic centrally. Each participant
trains locally and only model updates are shared and aggregated on the
server, using Federated Averaging (FedAvg) and FedProx.

## Datasets

Three recent IoT / IIoT datasets:

| Key | Dataset | Year |
| --- | ------- | ---- |
| d1_ciciot2023 | CICIoT2023 | 2023 |
| d2_diad2024 | CIC IoT-DIAD 2024 | 2024 |
| d3_datasense2025 | DataSense / CIC-IIoT-2025 | 2025 |

Raw files are not committed. Place them under data/raw/ (see
config.yaml); processed splits go under data/processed/.

## Models

Federated models (the only models used for federation):

- MLP: d -> 128 -> 64 -> 2, dropout 0.2, no BatchNorm (src/models.py)
- 1D-CNN: 1D convolutions over the feature vector, no BatchNorm (src/models.py)

Baselines (local / centralized only, never federated):

- Random Forest (RF)
- XGBoost

## Evaluation protocols

1. Within-dataset: train and test on the same dataset.
2. Cross-dataset: train on one dataset, test on another.
3. Federated: FedAvg / FedProx across the three datasets as clients.
4. Leave-one-dataset-out (LODO): federate on two datasets, test on the held-out third.

Primary metric: macro-F1, with false positive rate (FPR) as the
co-primary operational metric. Also reported: accuracy, precision,
recall, F1, FNR and AUROC (see src/metrics.py).

## Reproducibility

- Seeds: 42, 123, 2026. Every experiment is repeated with each seed.
- Split: 70 / 10 / 20 (train / validation / test), stratified.
- Per-dataset cap: 300000 rows (see config.yaml).
- Federated training: 30 rounds, local epochs 1 and 3,
  FedProx mu in {0.01, 0.1}.

## Project layout

FL-IDS/
  README.md, requirements.txt, config.yaml, .gitignore
  src/preprocess.py, src/models.py, src/fed.py, src/metrics.py, src/features.py
  notebooks/01_profile_d1.ipynb, 01_profile_d2.ipynb, 01_profile_d3.ipynb
  data/raw/ (not committed), data/processed/ (not committed)
  results/checkpoints/ (not committed)

## Setup

  pip install -r requirements.txt

## Status

Scaffold only. No training has been run and no datasets have been
downloaded yet.
