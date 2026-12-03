# FL-IDS — Kaggle pilot run-book FOR THE AGENT (2 datasets, 1 seed)

**Read this as the agent running the pilot, not as the user.** The user has
already opened Kaggle in his own browser (Chrome profile "Muntahirul") and
stays out of the run itself — YOU run the notebook in his open device-browser
tab, cell by cell, and report back only what you verified there. Do not ask
him to run anything. Do not touch Kaggle from any other browser or profile.

Pilot run: **CICIoT2023 + CIC IoT-DIAD 2024 only**, 5 shared features
(`ack_count`, `fin_count`, `flow_duration`, `rst_count`, `syn_count`), one
client per dataset, single seed **42**. DataSense is deliberately NOT in this
run — the 3-way shared-feature intersection is empty, so the trio run is
refused by the compatibility gate until the harmonisation decision is made
(separate PR later). Do NOT run `configs/research.yaml` (trio) on Kaggle yet.

The notebook that does all of this:
`notebooks/FL_IDS_Kaggle_Pilot.ipynb` on branch `kaggle/pilot-2dataset`
(10 cells). The steps below are the same commands, written out so you can
check what the notebook is doing and recover by hand if a cell fails.

## 0. PRE-FLIGHT ACCOUNT CHECK — first thing, before anything runs

Do this before creating or running any notebook. Nothing below happens until
this check passes.

- Look at the Kaggle tab that is already open in the user's browser. It must
  be the **ONE original Kaggle tab** in the **Muntahirul Chrome profile**.
  Stay in that tab for the whole session. **Do not open a second Kaggle tab**
  — going to another tab loses the session (standing rule from the GovReport
  work). Do not open Kaggle in any other profile or browser.
- Check the signed-in account: click the Kaggle avatar / account menu and
  read the account name. It must be the **FL-IDS Kaggle account** (the
  account signed in under the Muntahirul profile). It must NOT be the
  **GovReport Kaggle account** (the one signed in under the Default profile).
- **Hard rule — wrong account means STOP.** If the signed-in account is the
  GovReport account, or any account you cannot confirm is the FL-IDS one:
  run nothing, create nothing, do not touch the session. Report to the user
  that the open tab is signed in to the wrong Kaggle account and wait for
  him to fix it. Never switch accounts yourself, and **NEVER log out or
  switch accounts in the Default profile's GovReport tab** — the GovReport
  Kaggle session lives there and touching it breaks that work.
- Only when the account is confirmed as the FL-IDS account do you continue
  to section 1.

## 1. NOTEBOOK SETUP — get the 10 cells into a new Kaggle notebook

- Source file (branch `kaggle/pilot-2dataset`):
  `https://github.com/montaherul2/FL-IDS/blob/kaggle/pilot-2dataset/notebooks/FL_IDS_Kaggle_Pilot.ipynb`
  (raw:
  `https://raw.githubusercontent.com/montaherul2/FL-IDS/kaggle/pilot-2dataset/notebooks/FL_IDS_Kaggle_Pilot.ipynb`)
- In the confirmed FL-IDS tab, create a new Kaggle notebook and get the
  10 cells in verbatim from that file — preferred route: import / upload the
  `.ipynb` file directly into Kaggle. Fallback if import is unavailable:
  create a blank notebook and copy the cells verbatim from the file, in
  order, code cells as code and markdown cells as markdown.
- Before running anything, verify the cells in Kaggle match the file: 10
  cells, same order, same commands (clone this branch, LFS pull, pip
  install, setup, pytest, optional smoke, audit with seed 42, train with
  seed 42, zip outputs). If any cell differs, fix it from the file first —
  do not run a notebook you have not checked against the file.
- Right sidebar: **Accelerator → GPU (T4)**. **Internet → ON** (needed to
  clone the repo and fetch the Git LFS data).
- No input dataset is needed: the processed splits are already in the repo.

## 2. EXACT COMMANDS — in order (what the notebook cells run)

Run the cells in order. The commands below are the same ones, so a failed
cell can be re-run or recovered by hand without guessing.

### 2a. Clone the repo (this PR's branch)

```bash
git clone --branch kaggle/pilot-2dataset --depth 1 https://github.com/montaherul2/FL-IDS.git
cd FL-IDS
```

- Clone with `GIT_LFS_SKIP_SMUDGE=1` if you want the LFS fetch as its own
  visible step (the pilot notebook does this); plain `git clone` also works.
- Until PR #11 is merged, the pilot files live on branch
  `kaggle/pilot-2dataset`. **After the PR is merged, use `main` instead**
  (`git clone --branch main ...`).

### 2b. Fetch the processed splits (Git LFS) and check they are real

```bash
git lfs pull
ls -la datasets/ciciot2023/processed datasets/diad-2024/processed
```

- The splits are in the repo as Git LFS objects. Without this step the
  `.parquet` files are 134-byte pointers and the audit will fail.
- Check the sizes look real (train files are tens of MB), **not 134 bytes**.
  A 134-byte `.parquet` is a pointer, not data — do not proceed past it.

### 2c. Install dependencies, validate the environment, run the tests

```bash
pip install -r requirements.txt
python scripts/setup_environment.py
python -m pytest -q
```

`requirements.txt` installs (all pinned): `joblib`, `matplotlib`, `numpy`,
`pandas`, `psutil`, `pyarrow`, `PyYAML`, `scikit-learn`, `seaborn`,
`torch==2.8.0`, `pytest`. The setup script validates the training device
(GPU) and the MLP forward/backward + optimizer; `pytest` runs the framework
tests. **If any of these fail, STOP and report the exact error — do not
train.**

### 2d. Optional quick check: synthetic smoke test

```bash
python scripts/create_smoke_data.py
python scripts/run_experiments.py --config configs/smoke.yaml --stage all
```

Runs the pipeline on tiny synthetic data first, so an environment problem
shows up in seconds instead of after the real run. This is NOT research
evidence. Skip it if you are in a hurry — the audit below is the real
prerequisite.

### 2e. Audit first — do not train until this passes

```bash
python scripts/run_experiments.py --config configs/pilot-2dataset.yaml --stage audit --set reproducibility.seeds=[42]
```

- The audit checks the datasets load, the labels map, and the 2 datasets are
  cross-dataset compatible on the 5 shared features.
- **Expect the website download attempt to FAIL.** The config tries the
  official CIC pages first (`source_priority: [website, github_splits]`), and
  direct download from Kaggle usually 403s / hits a registration wall. That
  is normal. The run then falls back to the processed splits already in the
  repo (`github_splits`) — that fallback is what actually runs.
- **Single seed 42 only.** The config file lists `reproducibility.seeds:
  [42, 123, 2026]` for the full run later, so this pilot pins
  `--set reproducibility.seeds=[42]` on the command line instead of editing
  the config. Without that flag the run would do all 3 seeds.
- If the audit refuses or errors, stop and report the exact error — do not
  train around it, and do not zero-fill features to force it through.

### 2f. Train and evaluate (single seed 42)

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

## 3. VERIFICATION DURING THE RUN — what to check, and how to judge it

- **Audit cell:** it must report the datasets as cross-dataset compatible
  (`compatible: true`) on exactly the 5 shared features, with 2 clients
  (one per dataset). If it says incompatible, or lists different features
  or a different client count, stop and report the audit output verbatim.
- **Training cell:** confirm the run is actually progressing — round
  numbers advancing, loss / metrics printing — before telling anyone it is
  running. Never report a run as "going" from a cell that was merely
  started; only from output you have seen.
- **Judge by macro-F1, never accuracy.** DIAD train is **95.7% dos_ddos /
  1.4% benign** — a model that predicts "attack" for everything scores
  ~96% accuracy and learns nothing. The config's primary metrics are
  `macro_f1`, `attack_recall`, `fpr`. Report macro-F1 per dataset and
  overall, per round as it prints; accuracy is listed only as an additional
  metric, never the headline.
- Report only numbers you verified in the browser tab. Do not quote a
  number from memory, from the sandbox, or from an earlier run.

## 4. OUTPUTS — download ALL of them, then to Drive

- Download **everything** under `results/pilot-2dataset/` (standing rule:
  always download all Kaggle output files every time — never leave output
  only in the live session).
- Easiest is the zip the notebook makes:
  `/kaggle/working/FL-IDS-pilot-2dataset-results.zip` (the whole
  `results/pilot-2dataset/` tree). By hand:
  `python -c "import shutil; print(shutil.make_archive('/kaggle/working/FL-IDS-pilot-2dataset-results', 'zip', 'results/pilot-2dataset'))"`.
- Upload the downloaded files to the Google Drive folder **"hi"** so the
  results come back to the sandbox for staging (same Drive route as the
  DIAD downloads).
- Also keep `RUN_COMPLETE`-style notes if the run prints a run ID or timing:
  run ID, start/end time, and the macro-F1 numbers, pasted with the upload.
- No Kaggle runtime number is claimed anywhere in this run-book: the only
  timing statement is that T4 is substantially faster than the ~2.7 h
  sandbox-CPU estimate.

## 5. FAILURE HANDLING — cell fails, session drops, quota runs out

- **A cell fails:** read the exact error first. If it is a transient
  failure (network hiccup, LFS fetch, pip mirror), fix the cause and
  re-run that cell. If `pytest` or the audit fails, do NOT train around it
  — stop and report the exact error. If a step takes too long, retry rather
  than wait indefinitely, judging case by case: a big save or a real run
  may legitimately take time, but a hung cell with no output is a retry,
  not a wait.
- **The session drops / the tab is lost:** do not open a second Kaggle tab
  to recover. Report the real state (what finished, what was lost, which
  outputs were already downloaded) and let the user re-open the session;
  then re-run the pre-flight account check (section 0) before resuming.
  Anything not downloaded is gone — that is why section 4 downloads
  everything as soon as it exists.
- **Quota runs out:** stop the run, report the quota state as shown in
  Kaggle, and do not start a second run or switch accounts to work around
  it. The remaining work waits for the quota reset.
- **Never claim a run is going before it is verified going.** "Started",
  "queued", or "cell running" is not "training". Report the real state:
  what you saw in the tab, the last output line, and the numbers so far —
  or say plainly that you do not know yet.

## What PR #11 contains

- `configs/pilot-2dataset.yaml` — pilot config, copied as-is (2 datasets,
  5 shared features, `output_dir: results/pilot-2dataset`).
- `configs/datasets.yaml` — NOT in this PR: it already exists on `main` and
  the pilot config resolves `spec_file: datasets.yaml` against it.
- `notebooks/FL_IDS_Kaggle_Pilot.ipynb` — the notebook version of this
  run-book (adapted from the earlier trio Kaggle notebook; main's
  `notebooks/FL_IDS_Kaggle.ipynb` trio/benchmark notebook is untouched).
- `KAGGLE_GUIDE.md` — this file: the run-book for the agent executing the
  pilot in the user's open Kaggle tab.
