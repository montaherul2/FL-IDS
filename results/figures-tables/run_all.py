#!/usr/bin/env python3
"""Step 6 runner: rebuild ALL figures and tables for both runs + the
pilot-vs-trio delta table with one command.

Usage:
    python run_all.py [--pilot DIR] [--trio DIR] [--out DIR]

Defaults:
    --pilot  ~/workspace/flids-audit/pilot-results/3seed/extracted
    --trio   ~/workspace/flids-audit/trio-results/3seed/extracted
    --out    <this folder>/outputs

If the trio directory does not exist yet, the runner builds everything for
the pilot only and says so clearly (delta table + trio figures are skipped
until Run 2 lands). When Run 2 lands, run the same command again with no
arguments and everything regenerates.
"""
import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_figures
import build_tables
from flids_common import load_run

BASE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PILOT = os.path.expanduser(
    "~/workspace/flids-audit/pilot-results/3seed/extracted")
DEFAULT_TRIO = os.path.expanduser(
    "~/workspace/flids-audit/trio-results/3seed/extracted")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot", default=DEFAULT_PILOT)
    ap.add_argument("--trio", default=DEFAULT_TRIO)
    ap.add_argument("--out", default=os.path.join(BASE, "outputs"))
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    log = []
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log.append("# Step 6 run log — %s\n" % now)
    log.append("pilot dir: %s" % args.pilot)
    trio_dir = args.trio if args.trio and os.path.isdir(args.trio) else None
    if args.trio and not trio_dir:
        print("NOTE: trio dir not found (%s) — pilot-only mode." % args.trio)
        log.append("trio dir: %s (NOT FOUND — pilot-only mode)" % args.trio)
    else:
        log.append("trio dir: %s" % args.trio)

    pilot = load_run("pilot", args.pilot)
    log.append("pilot run id: %s, seeds %s" % (pilot.run_id, pilot.seeds))
    build_tables.write_test_table(pilot, args.out)
    build_tables.write_val_table(pilot, args.out)
    rep = build_tables.write_verification(pilot, args.out)
    log.append("pilot verification: %s" % rep["verdict"])
    print("pilot tables done, verification: %s" % rep["verdict"])

    trio = None
    if trio_dir:
        trio = load_run("trio", trio_dir)
        log.append("trio run id: %s, seeds %s" % (trio.run_id, trio.seeds))
        build_tables.write_test_table(trio, args.out)
        build_tables.write_val_table(trio, args.out)
        rep = build_tables.write_verification(trio, args.out)
        log.append("trio verification: %s" % rep["verdict"])
        print("trio tables done, verification: %s" % rep["verdict"])
        build_tables.write_delta(pilot, trio, args.out)
        log.append("delta table: written")

    build_figures.val_curves(pilot, args.out)
    build_figures.collapse_figure(pilot, args.out)
    runs = [("pilot", pilot)]
    if trio is not None:
        build_figures.val_curves(trio, args.out)
        build_figures.collapse_figure(trio, args.out)
        runs.append(("trio", trio))
        build_figures.test_bars(runs, args.out,
                                combined_name="fig_test_bars_pilot_vs_trio.png")
    else:
        build_figures.test_bars(runs, args.out)

    log.append("figures: %s"
               % ", ".join(sorted(f for f in os.listdir(args.out)
                                  if f.endswith(".png"))))
    log.append("tables: %s"
               % ", ".join(sorted(f for f in os.listdir(args.out)
                                  if f.endswith((".csv", ".md", ".tex", ".json")))))
    with open(os.path.join(args.out, "RUN_LOG.md"), "w") as f:
        f.write("\n".join(log) + "\n")
    print("done. Outputs in %s" % args.out)
    if trio is None:
        print("PILOT-ONLY mode: re-run this command after Run 2 lands to "
              "regenerate everything including the delta table.")


if __name__ == "__main__":
    main()
