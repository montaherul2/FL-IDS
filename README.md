# FL-IDS research framework

This branch adds a reproducible framework for studying federated learning
baselines for binary intrusion detection. The earlier demo and its data
materials remain in the repository; the new implementation is in `src/flids/`.
The code simulates federated clients in one process. It is not a deployment
system, does not transmit traffic, and does not provide differential privacy.

## Research status

The framework and synthetic smoke workflow are implemented and tested. No
real-dataset research result is included or claimed. The configured
CICIoT2023 and Edge-IIoTset sources must be supplied, audited, and mapped
before the two-dataset experiment can run. In particular, a shared feature
name is not proof that its measurement semantics are comparable. See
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

The original CSV schemas are not treated as compatible for cross-dataset
FedAvg. Use the same packet extractor on both publishers' PCAP captures:

1. Obtain the PCAP releases from authorized sources and extract them while
   preserving the publishers' benign/attack directory names. CICIoT2023 access
   is through UNB; Edge-IIoTset access is through IEEE DataPort. The repository
   does not embed credentials or assume direct-download URLs.
2. Extract a shared packet-level schema. For a small pipeline check, add
   `--max-packets-per-capture 1000`; this is deliberately marked incomplete and
   the research audit will refuse it. Omit that option for a full extraction:

   ```powershell
   python scripts/extract_pcaps.py --config configs/research_pcap.yaml `
     --ciciot-root data/raw/ciciot2023/PCAP `
     --edge-root data/raw/edge_iiotset `
     --output-dir data/derived/pcap
   ```

3. Audit the complete extraction before preparation or training:

   ```powershell
   python scripts/run_experiments.py --config configs/research_pcap.yaml --stage audit
   ```

   The audit verifies the extraction manifests, shared schema, and labels.
   Then inspect `results/reports/dataset_profile.md` and the manifests in
   `data/derived/pcap/`. Do not proceed if a dataset is missing, a capture
   label is unknown, or the audit fails.
4. Check available disk and RAM before running:

   ```powershell
   python scripts/run_experiments.py --config configs/research_pcap.yaml --dry-run
   python scripts/run_experiments.py --config configs/research_pcap.yaml --stage all
   ```

   PCAP extraction itself is streamed, but the current training preparation
   loads the derived dataset into memory. A full capture set may exceed a
   Colab runtime's RAM or disk; do not treat a bounded pilot as a full-dataset
   result.

   To override a path without editing YAML:

   ```powershell
   python scripts/run_experiments.py --config configs/research.yaml --stage audit `
     --set datasets.entries.ciciot2023.path=data/raw/ciciot2023 `
     --set datasets.entries.edge_iiotset.path=data/raw/edge_iiotset
   ```

The configured two-dataset run intentionally stops if data are missing, labels
are unknown, or feature compatibility has not been confirmed. The current data
preparation path loads data into memory; do not launch a full run unless the
runtime has enough RAM. Explicit row sampling is available for development
only, is recorded in artifacts, and must not be used as an unreported
full-dataset experiment.

The [official CICIoT2023 page](https://www.unb.ca/cic/datasets/iotdataset-2023.html)
describes its original PCAP directory and links the dataset download portal.
The [Edge-IIoTset IEEE DataPort record](https://ieee-dataport.org/documents/edge-iiotset-new-comprehensive-realistic-cyber-security-dataset-iot-and-iiot-applications)
lists PCAP files and requires sign-in to access files. It lists CC BY 4.0 and
states that academic research use is free. The record also links the author's
Kaggle listing for updates, but its license metadata differs; verify the terms
for the exact copy you use. See [dataset acquisition and audit](docs/DATASET_AUDIT.md)
for provenance, labels, and the extraction schema.

The PCAP extractor maps the nearest matching directory to a binary label using
explicit dataset rules; unknown or ambiguous labels fail rather than being
silently treated as attacks. The `configs/research_pcap.yaml` workflow derives
both datasets' features from PCAPs with the same extractor. The original CSV
workflow remains useful for per-dataset baselines, but is not assumed to be
cross-dataset compatible.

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
