#!/usr/bin/env bash
# Step 6 runner shortcut: rebuild all figures + tables with defaults.
# When Run 2 (trio 3-seed) lands in ~/workspace/flids-audit/trio-results/3seed/extracted,
# just run this script again with no arguments.
set -euo pipefail
cd "$(dirname "$0")"
/home/hatch/workspace/.venvs/fl-ids-env/bin/python run_all.py "$@"
