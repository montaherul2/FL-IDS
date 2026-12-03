# FL-IDS research framework

This framework provides a reproducible study of federated learning
baselines for binary intrusion detection. The earlier demo and its data
materials remain in the repository; the new implementation is in `src/flids/`.
The code simulates federated clients in one process. It is not a deployment
system, does not transmit traffic, and does not provide differential privacy.

## Research status

The framework and synthetic smoke workflow are implemented and tested. No
real-dataset research result is included or claimed. The processed splits
for the full trio (CICIoT2023, DIAD 2024, DataSense) are shipped in the
repo (`datasets/<name>/processed/`) and all three are enabled in
`configs/research.yaml` (ONE person, ONE run, 3 dataset-clients). But
`data.confirmed_shared_features` is EMPTY on purpose: measured from the
real splits, the 3-way shared-feature intersection is 0 (see
[the dataset audit](docs/DATASET_AUDIT.md)), so the compatibility gate
refuses the 3-dataset run until the harmonisation decision is made.
The 2-dataset CICIoT2023+DIAD run works today with 5 shared features
([ack_count, fin_count, flow_duration, rst_count, syn_count]).
Edge-IIoTset is a backup / unseen-domain test only. In particular, a
shared feature name is not proof that its measurement semantics are
comparable. See
[the dataset audit](docs/DATASET_AUDIT.md) and [the repository audit](docs/REPOSITORY_AUDIT.md).

Do not claim novelty solely because a dataset pairing is believed to be new.
Search the current literature and frame the contribution around a testable
question, such as the effect of client and dataset heterogeneity on
generalization, attack recall, and false alarms.

## Quick start

Use Python 3.10 or later:

```powershell
python -m pip install -r requirements.txt
python scripts/setup_environment.py
python -m pytest -q
python scripts/create_smoke_data.py
python scripts/run_experiments.py --config configs/smoke.yaml --stage all
```

The smoke run uses generated data only. It checks the training, federated,
evaluation, checkpoint, and reporting paths; its scores are not evidence about
network intrusion detection.

## Real-data workflow

1. Obtain data from authorized sources and preserve the publisher's original
   files. The repository does not embed credentials or assume direct-download
   URLs. The processed splits for CICIoT2023, DIAD 2024 and DataSense are
   already in the repo under `datasets/<name>/processed/`; raw files are
   pointers only (see the per-dataset READMEs and
   `datasets/<name>/raw/download-*.sh`).
2. Put each extracted dataset under its configured path (defaults:
   `datasets/ciciot2023/processed`, `datasets/diad-2024/processed` and
   `datasets/datasense-2025/processed`), or override the paths. Data-source
   priority is website first, GitHub fallback (see `source_priority` in
   configs/research.yaml): the repo splits are the fallback that actually
   runs, because direct website download usually fails from Kaggle/Colab.
3. Run a dry run and audit before training:

   ```powershell
   python scripts/run_experiments.py --config configs/research.yaml --dry-run
   python scripts/run_experiments.py --config configs/research.yaml --stage audit
   ```

4. Review the label report and candidate features. Consult the dataset
   publications; `data.confirmed_shared_features` in
   `configs/research.yaml` is currently EMPTY because the measured
   3-way intersection is 0 (see the config comment). Do not fill it by
   hand without running the loader check, do not choose features based
   on test results, and do not fill absent features with zero.
5. Estimate the workload and run the complete workflow:

   ```powershell
   python scripts/run_experiments.py --config configs/research.yaml --dry-run
   python scripts/run_experiments.py --config configs/research.yaml --stage all
   ```

   To override a path without editing YAML:

   ```powershell
   python scripts/run_experiments.py --config configs/research.yaml --stage audit `
     --set datasets.entries.ciciot2023.path=datasets/ciciot2023/processed `
     --set datasets.entries.iot_diad2024.path=datasets/diad-2024/processed `
     --set datasets.entries.datasense-2025.path=datasets/datasense-2025/processed
   ```

The configured two-dataset run intentionally stops if data are missing, labels
are unknown, or feature compatibility has not been confirmed. The current data
preparation path loads data into memory; do not launch a full run unless the
runtime has enough RAM. Explicit row sampling is available for development
only, is recorded in artifacts, and must not be used as an unreported
full-dataset experiment.

Data-source priority is website first, GitHub fallback. The official
sources are [CICIoT2023 at UNB](https://www.unb.ca/cic/datasets/iotdataset-2023.html),
[DIAD 2024 at CIC](https://www.unb.ca/cic/datasets/iot-diad-2024.html) and
[DataSense at CIC](https://cicresearch.ca/IOTDataset/Datasense/browse.php);
the CIC browse pages are direct download but require registration, and
the site may 403 direct requests from a fresh session — so download in
your own Chrome, upload to the Google Drive folder 'hi', and stage from
Drive. The one verified direct download is the CICIoT2023 Hugging Face
mirror (see `download_url` in configs/datasets.yaml). The GitHub
fallback is the processed splits already in this repo, which is what
actually runs on Kaggle/Colab. Edge-IIoTset (backup only) comes from
its [IEEE DataPort record](https://ieee-dataport.org/documents/edge-iiotset-new-comprehensive-realistic-cyber-security-dataset-iot-and-iiot-applications).
Both pages link to the publisher's dataset access route; the
DataPort record requires sign-in to access files. It lists CC BY 4.0 and
states that academic research use is free. The record also links the author's
Kaggle listing for updates, but its license metadata differs; verify the
terms for the exact copy you use. See [dataset acquisition and audit](docs/DATASET_AUDIT.md)
for provenance and compatibility requirements.

The CICIoT2023 CSV files in this release use class-specific parent folders
instead of an in-file label column. The configured loader maps `Benign_Final`
to benign and the explicitly listed attack folders to attack; unknown folder
labels are not silently treated as attacks.

## Runtime and recovery

At startup the runner reports platform, CPU/RAM/disk, CUDA/GPU details, and
validates a small model operation. CUDA is selected when available; otherwise
the run uses CPU. Mixed precision is used only when enabled and validated.
OOM retries use configured smaller batch sizes and record the effective
settings; they do not silently discard samples.

Runs write to `results/raw/<run-id>/` by default, with aggregate tables,
figures, and reports under `results/`. Set `project.persist_dir` to mirror
checkpoints and stage outputs to persistent storage. Resume a run with:

```powershell
python scripts/run_experiments.py --config configs/research.yaml --stage all `
  --resume-run <run-id>
```

The saved configuration must match the checkpoint. Google Colab and Kaggle
orchestration notebooks are in [notebooks/](notebooks/). Colab mounts Drive for
persistent checkpoints; Kaggle reads attached data from `/kaggle/input` and
writes results under `/kaggle/working`.

## Metrics and protocols

The primary metrics are binary macro-F1, attack recall, and false-positive
rate (FPR). Results also include accuracy, precision, attack F1, FNR,
specificity, balanced accuracy, MCC, ROC-AUC, and PR-AUC where defined.
Labels are `0 = benign` and `1 = attack`; FPR is false benign alarms divided by
all benign examples. Results are reported per dataset and by simulated client
test partition. See [methodology](docs/METHODOLOGY.md),
[experiment design](docs/EXPERIMENTS.md), and [results guide](docs/RESULTS_GUIDE.md).

## Project map

- `src/flids/`: configuration, data, preprocessing, training, federation,
  evaluation, runtime, orchestration, and reports.
- `configs/`: primary study, dataset label/source metadata, and smoke settings.
- `scripts/`: CLI entry points for audit, preparation, experiment execution,
  evaluation, and reporting.
- `tests/`: focused unit and integration tests.
- `notebooks/`: Colab and Kaggle orchestration notebooks.
- `docs/`: dataset, methodology, reproducibility, results, and repository
  documentation.

## Responsible interpretation

Federated learning here is an in-process simulation. Communication volume is
an estimate based on model-state bytes and does not include protocol overhead;
no privacy guarantee is measured. A dataset-specific split can still contain
capture, device, or temporal dependence. Report the exact source version,
preprocessing, split method, client partition, seeds, and limitations.
