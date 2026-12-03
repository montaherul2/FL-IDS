# FL-IDS — Kaggle pilot run guide (2 datasets, 1 seed)

Pilot run: **CICIoT2023 + CIC IoT-DIAD 2024 only**, 5 shared features
(`ack_count`, `fin_count`, `flow_duration`, `rst_count`, `syn_count`), one client
per dataset, single seed **42**. DataSense is deliberately NOT in this run — the
3-way shared-feature intersection is empty, so the trio run is refused by the
compatibility gate until the harmonisation decision is made (separate PR later).

There is also a notebook that does all of this for you:
`notebooks/FL_IDS_Kaggle_Pilot.ipynb` — open it on Kaggle and click **Run All**.
The steps below are the same commands, written out so you can run them by hand
or check what the notebook is doing.

## 0. Which browser profile — read this first

- Use the **second Chrome profile "Muntahirul"**. The Kaggle account signed in
  there is a DIFFERENT account from the GovReport one.
- **NEVER log out or switch accounts in the Default profile's GovReport tab.**
  The GovReport Kaggle session lives in that tab; touching it breaks that work.

## 1. New Kaggle notebook

- On Kaggle (Muntahirul profile), create a new notebook.
- Right sidebar: **Accelerator → GPU (T4)**. **Internet → ON** (needed to clone
  the repo and fetch the Git LFS data).
- No input dataset is needed: the processed splits are already in the repo.

## 2. Clone the repo and check out this PR's branch

```bash
git clone --branch kaggle/pilot-2dataset --depth 1 https://github.com/montaherul2/FL-IDS.git
cd FL-IDS
```

- Clone with `GIT_LFS_SKIP_SMUDGE=1` if you want the LFS fetch as its own
  visible step (the pilot notebook does this); plain `git clone` also works.
- Until this PR is merged, the pilot files live on branch
  `kaggle/pilot-2dataset`. **After the PR is merged, use `main` instead**
  (`git clone --branch main ...`).

## 3. Fetch the processed splits (Git LFS)

```bash
git lfs pull
ls -la datasets/ciciot2023/processed datasets/diad-2024/processed
```

- The splits are in the repo as Git LFS objects. Without this step the
  `.parquet` files are 134-byte pointers and the audit will fail.
- `.gitattributes` marks the LFS files (the 3 files over 50 MB in `datasets/`).
  The two pilot datasets' splits are small plain git objects, but `git lfs pull`
  is still the safe step — it materialises anything that is a pointer.
- Check the sizes look real (train files are tens of MB), not 134 bytes.

## 4. Install dependencies

```bash
pip install -r requirements.txt
python scripts/setup_environment.py
python -m pytest -q
```

`requirements.txt` installs (all pinned): `joblib`, `matplotlib`, `numpy`,
`pandas`, `psutil`, `pyarrow`, `PyYAML`, `scikit-learn`, `seaborn`,
`torch==2.8.0`, `pytest`. The setup script validates the training device
(GPU) and the MLP forward/backward + optimizer; `pytest` runs the framework
tests. If any of these fail, stop and report the error — do not train.

## 5. Optional quick check: synthetic smoke test

```bash
python scripts/create_smoke_data.py
python scripts/run_experiments.py --config configs/smoke.yaml --stage all
```

Runs the pipeline on tiny synthetic data first, so an environment problem
shows up in seconds instead of after the real run. This is NOT research
evidence. Skip it if you are in a hurry — the audit below is the real
prerequisite.

## 6. Audit first — do not train until this passes

```bash
python scripts/run_experiments.py --config configs/pilot-2dataset.yaml --stage audit --set reproducibility.seeds=[42]
```

- The audit checks the datasets load, the labels map, and the 2 datasets are
  cross-dataset compatible on the 5 shared features.
- **Expect the website download attempt to FAIL.** The config tries the
  official CIC pages first (`source_priority: [website, github_splits]`), and
  direct download from Kaggle usually 403s / hits a registration wall. That is
  normal. The run then falls back to the processed splits already in the repo
  (`github_splits`) — that fallback is what actually runs.
- **Single seed 42 only.** The config file lists `reproducibility.seeds:
  [42, 123, 2026]` for the full run later, so this pilot pins
  `--set reproducibility.seeds=[42]` on the command line instead of editing
  the config. Without that flag the run would do all 3 seeds.
- If the audit refuses or errors, stop and report the exact error — do not
  train around it, and do not zero-fill features to force it through.

## 7. Train and evaluate (single seed 42)

```bash
python scripts/run_experiments.py --config configs/pilot-2dataset.yaml --stage all --set reproducibility.seeds=[42]
```

- This is the long step. **One run at a time** — do not start a second run
  while this one is going.
- On a T4 this is substantially faster than the ~2.7 h sandbox-CPU estimate.
  That number was measured on CPU, not on Kaggle — no Kaggle runtime is
  claimed here, so do not treat any hour count as a promise.
- Outputs go to `results/pilot-2dataset/` (the config's `output_dir`).
- Do NOT run `configs/research.yaml` (trio) on Kaggle yet — it comes in a
  later PR after the DataSense mapping is validated.

## 8. Judge by macro-F1, never accuracy

- DIAD train is **95.7% dos_ddos / 1.4% benign** — a model that predicts
  "attack" for everything scores ~96% accuracy and learns nothing.
- The config's primary metrics are `macro_f1`, `attack_recall`, `fpr`.
  Report macro-F1 per dataset and overall; accuracy is listed only as an
  additional metric, never the headline.

## 9. Download ALL output files, then upload to Drive

- Download **everything** under `results/pilot-2dataset/` (standing rule:
  always download all Kaggle output files every time — never leave output
  only in the live session).
- Easiest is the zip the notebook makes:
  `/kaggle/working/FL-IDS-pilot-2dataset-results.zip` (the whole
  `results/pilot-2dataset/` tree). By hand:
  `python -c "import shutil; print(shutil.make_archive('/kaggle/working/FL-IDS-pilot-2dataset-results', 'zip', 'results/pilot-2dataset'))"`.
- Upload the downloaded files to the Google Drive folder **"hi"** so the
  results come back to the workspace.
- Also keep `RUN_COMPLETE`-style notes if the run prints a run ID or timing:
  run ID, start/end time, and the macro-F1 numbers, pasted with the upload.

## What this PR contains

- `configs/pilot-2dataset.yaml` — pilot config, copied as-is (2 datasets,
  5 shared features, `output_dir: results/pilot-2dataset`).
- `configs/datasets.yaml` — NOT in this PR: it already exists on `main` and
  the pilot config resolves `spec_file: datasets.yaml` against it.
- `notebooks/FL_IDS_Kaggle_Pilot.ipynb` — the notebook version of this guide
  (adapted from the earlier trio Kaggle notebook; main's
  `notebooks/FL_IDS_Kaggle.ipynb` trio/benchmark notebook is untouched).
- `KAGGLE_GUIDE.md` — this file.
