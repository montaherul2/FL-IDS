"""Build CICIoT2023 processed splits from the HF mirror parquet files.

The mirror (singhsachin82736/CIC-IoT-2023-neto-full, random_3way) already
has 80/10/10 splits, but the paper plan uses stratified 70/10/20 with a
300k training-row cap, so the splits are rebuilt here from the full
46,686,579 rows.

Memory: the full frame does not fit in RAM, so each parquet file is read
in 1M-row batches and a uniform 1% sample is taken per batch (seed 42).
Per-batch uniform sampling stays representative even if the file is
ordered by attack type. The working set (~467k rows) then goes through
the pipeline's own steps: clean (dropna + dedupe), cap 300k, drop
identifiers, harmonise labels, stratified 70/10/20 split.

Features are the NATIVE 46 mirror features (identifiers dropped), NOT the
pipeline's 28-feature harmonised set: that mapping zero-fills ~15 of 28
features for this dataset (no ports, no fwd/bwd packet/byte columns in
the mirror) and drops the statistical features. Labels ARE harmonised
to the shared 7-label taxonomy (src/preprocess.py: harmonize_labels).
No scaling here: split before scaling, scaler fit on train only at
training time.

Output is Parquet (train.parquet/val.parquet/test.parquet), not CSV: the
pipeline already reads parquet (pyarrow in requirements.txt), and CSV
would be far larger than GitHub allows as a plain file (100 MB limit).
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from preprocess import harmonize_labels  # noqa: E402

LABEL_COLS = {"Label", "Label_orig", "attack_class", "label"}


def sample_mirror(files, fraction=0.01, seed=42):
    rng = np.random.default_rng(seed)
    parts = []
    total = 0
    for f in files:
        pf = pq.ParquetFile(f)
        n = pf.metadata.num_rows
        total += n
        print(f"{Path(f).name}: {n} rows")
        for batch in pf.iter_batches(batch_size=1_000_000):
            df = batch.to_pandas()
            k = max(1, int(len(df) * fraction))
            parts.append(df.sample(n=k, random_state=int(rng.integers(0, 2**31 - 1))))
    frame = pd.concat(parts, ignore_index=True)
    print(f"mirror total: {total} rows; sampled working set: {len(frame)} rows")
    return frame


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mirror", required=True, help="dir with the 3 random_3way parquet files")
    ap.add_argument("--out", required=True, help="output dir for train/val/test.csv")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--fraction", type=float, default=0.01)
    args = ap.parse_args()

    mdir = Path(args.mirror)
    files = sorted(mdir.glob("*.parquet"))
    assert len(files) == 3, f"expected 3 parquet files, found {len(files)}"
    frame = sample_mirror([str(f) for f in files], fraction=args.fraction, seed=args.seed)

    # Clean FIRST, on the full frame, exactly like the pipeline's step 1:
    # inf -> NaN, dropna, dedupe. Label columns are dropped AFTER dedupe.
    n0 = len(frame)
    frame = frame.replace([np.inf, -np.inf], np.nan)
    frame = frame.dropna()
    print(f"after dropna: {len(frame)} rows (dropped {n0 - len(frame)} inf/NaN rows)")
    frame = frame.drop_duplicates()
    print(f"after dedupe: {len(frame)} rows (dropped {n0 - len(frame)} total)")
    frame = frame.reset_index(drop=True)

    label = harmonize_labels(frame["Label"])
    label_orig = frame["Label"]
    features = frame.drop(columns=[c for c in frame.columns if c in LABEL_COLS])
    print(f"feature columns kept: {len(features.columns)}")
    print("harmonised label counts (working set):\n", label.value_counts().to_string())

    data = features.copy()
    data["label"] = label.to_numpy()
    data["label_orig"] = label_orig.to_numpy()
    if len(data) > 300000:
        data = data.sample(n=300000, random_state=args.seed)
        print(f"after cap: {len(data)} rows")

    y = data["label"]
    idx = np.arange(len(data))
    train_idx, rest_idx = train_test_split(idx, test_size=0.30, random_state=args.seed, stratify=y.to_numpy())
    val_idx, test_idx = train_test_split(rest_idx, test_size=(2.0 / 3.0), random_state=args.seed, stratify=y.iloc[rest_idx].to_numpy())
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, part in (("train", train_idx), ("val", val_idx), ("test", test_idx)):
        split = data.iloc[part].reset_index(drop=True)
        split.to_parquet(out / f"{name}.parquet", index=False)
        print(f"{name}: {len(split)} rows -> {out / f'{name}.parquet'}")
        print(f"  {name} labels: {dict(split['label'].value_counts())}")


if __name__ == "__main__":
    main()
