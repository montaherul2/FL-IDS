# Kaggle Guardian

I built this after losing a whole run. On 3 December 2026 my 3-seed FL-IDS
pilot run died mid-training on Kaggle and every result was gone, because
nothing was saved anywhere until the very end of the run. Three hours of
GPU, just gone. I did not want that to happen again, so I wrote this: a
small wrapper that runs the experiment one seed at a time, and after every
seed it zips that seed's results and pushes the zip to a GitHub branch.
If the session dies, the seeds that already finished are safe on GitHub,
and running it again skips them and carries on with the next seed.

## What it does

- Runs the seeds from the config one by one, not all in one go.
- After each seed: zips that seed's results and uploads the zip to the
  branch `results/guardian/<run-name>`, then updates `guardian-status.json`
  on the same branch (which seeds are done, which seed is running now,
  last heartbeat).
- The zip goes up in its own commit first, and the status naming that zip
  goes up second. If the session dies between the two, the next run scans
  the branch, finds the orphan zip and marks the seed done anyway instead
  of running it again.
- A seed is only counted as done if its zip is really on the branch. If
  the status says done but the zip is missing, the seed goes back to
  pending.
- If one seed fails, it gets recorded and the run moves on to the next
  seed instead of losing the whole run for one seed. A failed seed is
  retried at most twice.
- Heartbeat: while a seed is running, the status is re-uploaded every
  5 minutes by default, so anyone watching the branch can tell whether
  the run is alive or dead.

## What it does NOT do

It cannot restart a dead Kaggle session by itself. If the session dies,
someone (or a browser watcher) still has to press Run again. What it
guarantees is that the re-run never redoes a seed whose zip is already
on GitHub, so a dead session costs at most one seed, never the whole run.

## Setup

The GitHub token comes from the `GITHUB_TOKEN` environment variable.
On Kaggle, add it as a Kaggle Secret (Add-ons -> Secrets in the
notebook, name it `GITHUB_TOKEN`) — never paste it into a cell, and
never write it into any file. The token needs push access to the repo
(a classic personal access token with `repo` scope works).

No pip installs needed. Standard library only, so it runs in a bare
Kaggle session.

## Usage

From the repo root, in a Kaggle notebook cell:

```bash
python guardian.py --config configs/pilot-2dataset.yaml \
    --run-name pilot-3seed --repo montaherul2/FL-IDS
```

The runner defaults to `scripts/run_experiments.py` with `--stage all`,
and the seeds come from the config (`reproducibility.seeds`). Useful
options:

```bash
--seeds 42,123,2026        # override the config's seed list
--branch results/guardian/pilot-3seed   # default is results/guardian/<run-name>
--heartbeat-seconds 300    # status re-upload interval while a seed runs
--dry-run                  # print the plan and exit
```

To resume after a dead session, just run the same command again. It
reads `guardian-status.json` from the branch and skips the seeds that
are already there:

```
[guardian] resuming: seeds already done on GitHub: ['42']
[guardian] seed 42: already done on GitHub — skipping
```

## Where results land

- Branch `results/guardian/<run-name>` in the repo.
- One zip per seed: `results/guardian/<run-name>-seed-<seed>-<run-id>.zip`.
- `guardian-status.json` at the branch root, updated after every seed
  and every heartbeat.

## Tested

Kill/resume test with a dummy runner (28 s per seed, same CLI shape as
`run_experiments.py`), 3 seeds, sandbox, 4 Dec 2026:

- Kill test: SIGTERM mid-seed-2 training. Remote status showed
  `seeds_done: ['11']`, `current_seed: 22`; seed 11's zip was on the
  branch, seed 22 had none. Nothing was lost that had already finished.
- Resume test: the next run printed `resuming: seeds already done on
  GitHub: ['11']`, skipped seed 11, finished seeds 22 and 33, and ended
  with `done. seeds on GitHub: ['11', '22', '33']` — all three zips on
  the branch (commits `6aea9ef8`, `4d79e697`, `6aaa5782`).
- The first full run also proved the upload path end to end: three
  dummy-seed zips landed on the throwaway test branch before it was
  deleted.

The dummy runner and the test logs live in `tests/` (`dummy_runner.py`,
`test-config.yaml`, `guardian-verify-kill.log`,
`guardian-verify-resume.log`).
