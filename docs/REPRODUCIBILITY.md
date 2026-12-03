# Reproducibility and runtime

## Environment

Use Python 3.10+ and install pinned requirements with
`python -m pip install -r requirements.txt`. The run manifest records Python,
package versions, seed, and runtime hardware. CUDA is selected only when
available and validated; otherwise the experiment uses CPU. Mixed precision
is hardware-dependent and reported in the run metadata and training results.

For a paper, archive the exact source revision, configuration, dataset
release/file fingerprints, environment manifest, and generated outputs.
Version-control code and configs, not private credentials or restricted raw
data.

## Determinism

The run seeds Python, NumPy, and PyTorch. Deterministic PyTorch settings are
enabled according to configuration. GPU kernels and library/platform
differences can still produce small differences. Report the device, precision,
and seeds. Do not compare a mixed-precision run with a full-precision run
without recording the difference.

## Checkpoints and resume

Centralized/local models checkpoint at epoch boundaries; federated models
checkpoint at round boundaries. Configure `project.persist_dir` for checkpoint
mirroring to persistent storage. Resume with the same configuration and run
ID:

```powershell
python scripts/run_experiments.py --config configs/research.yaml --stage all --resume-run <run-id>
```

Completed stages are skipped. A training checkpoint is rejected if its seed,
algorithm, or saved settings do not match. After a cloud runtime disconnect,
restore the run directory and checkpoints before invoking resume.

## Resource and sampling policy

The runner records device, elapsed time, sample processing, effective batch
size, precision, GPU peak memory where available, RAM usage, and checkpoint
size where available. OOM retries use configured batch-size candidates and
record retries. No OOM fallback silently removes data.

Profiling reads supported tabular inputs in chunks. Full preparation and model
training currently require the selected data and transformed arrays to fit in
host RAM. There is no out-of-core training implementation yet; size the
runtime accordingly. Sampling is opt-in and recorded. Samples are for
development/smoke checks, not a substitute for the full dataset in reported
results.

## Cloud notebooks

- **Colab:** `notebooks/FL_IDS_Colab.ipynb` mounts Drive, stages data to local
  runtime storage, and configures a persistent checkpoint/results directory.
  Drive paths must be customized for the user's account.
- **Kaggle:** `notebooks/FL_IDS_Kaggle.ipynb` reads attached inputs from
  `/kaggle/input` and writes outputs to `/kaggle/working`. Download outputs
  before the temporary session ends.

Both notebooks run tests and a synthetic smoke workflow before the real-data
audit. These notebooks are orchestration examples and still require an actual
notebook runtime for platform-specific validation.
