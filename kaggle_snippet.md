# Kaggle Guardian — notebook cells

Paste these into the Kaggle notebook. One cell to set up, one cell to run.
Internet ON, GPU T4 x2. Before the first run, add the GitHub token as a
Kaggle Secret (Add-ons -> Secrets, name `GITHUB_TOKEN`) — never paste
the token into a cell.

## Cell 1 — setup (clone the repo + check the guardian is there)

```python
from pathlib import Path
import subprocess, sys

REPO_URL = 'https://github.com/montaherul2/FL-IDS.git'
BRANCH = 'kaggle-guardian'   # guardian.py lives on this branch for now

if not Path('FL-IDS').exists():
    subprocess.run(['git', 'clone', '--branch', BRANCH, '--depth', '1', REPO_URL], check=True)
%cd FL-IDS
assert Path('guardian.py').exists(), 'guardian.py missing — check the branch name'
print('guardian ready')
```

(Once `guardian.py` is merged to main, drop the `--branch` flag.)

## Cell 2 — run it (pilot 3-seed example)

```python
import os
assert os.environ.get('GITHUB_TOKEN'), 'add GITHUB_TOKEN as a Kaggle Secret first'
!python guardian.py --config configs/pilot-2dataset.yaml \
    --run-name pilot-3seed --repo montaherul2/FL-IDS
```

For the trio run, swap the config and the run name:

```python
!python guardian.py --config configs/pilot-trio.yaml \
    --run-name trio-3seed --repo montaherul2/FL-IDS
```

## If the session dies

Just run Cell 2 again in a fresh session (Cell 1 first if the repo is
gone too). The guardian reads `guardian-status.json` from the branch
`results/guardian/<run-name>` and skips every seed whose zip is already
there — it only runs the seeds that are still missing.

## Watching it

On GitHub, open the branch `results/guardian/<run-name>`:
`guardian-status.json` shows which seeds are done, which seed is
running now, and the last heartbeat time. One zip per finished seed sits
in `results/guardian/`.
