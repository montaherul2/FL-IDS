"""Build DIAD (CIC IoT-DIAD 2024) processed splits from the staged Flow CSVs.

Source: CIC IoT-DIAD 2024, Flow-Based Features (83 flow features).
Staged: 127 of 132 Flow CSVs (27,809,999 rows). The 5 missing files are
the DoS-TCP_Flood copies (base + parts 1/2/3/10) — the CIC server returns
them as ~400-560 byte stubs with no header, i.e. the server copies are
broken. They are NOT in the splits and are listed in the README.

IMPORTANT — the Label column is useless: every row in every staged file
carries the literal value 'NeedManualLabel'. The true label comes from
the FILENAME (e.g. DoS-SYN_Flood1.pcap_Flow.csv -> DoS-SYN_Flood,
BenignTraffic1.pcap_Flow.csv -> BenignTraffic). label_orig is that
filename-derived attack name; `label` is the harmonised 7-label
taxonomy from src/preprocess.py: harmonize_labels.

Features are DIAD's NATIVE 76 numeric flow features (identifiers
dropped: Flow ID, Src IP, Src Port, Dst IP, Dst Port, Protocol,
Timestamp), NOT the pipeline's 28-feature harmonised set. Labels ARE
harmonised to the shared 7-label taxonomy. No scaling here: split
before scaling, scaler fit on train only at training time.

Memory: the 27.8M rows do not fit in RAM, so a uniform ~1.19% sample
is taken per file (seed 42, proportional to file size, so the attack
distribution is preserved) -> ~331k working rows, then the pipeline's
own steps: clean (dropna + dedupe), cap 300k, stratified 70/10/20.

Clean FIRST, on the sampled frame, exactly like the pipeline's step 1:
inf -> NaN, dropna, dedupe. Identifiers and the useless Label column
are dropped AFTER dedupe, so rows that share features but differ in
Flow ID / timestamp are NOT treated as duplicates.

Packet files (15 staged) are NOT part of these splits — Flow only.
Output is Parquet (train.parquet/val.parquet/test.parquet), not CSV:
the pipeline already reads parquet (pyarrow in requirements.txt).
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from preprocess import harmonize_labels  # noqa: E402

IDENTIFIERS = {"Flow ID", "Src IP", "Src Port", "Dst IP", "Dst Port", "Protocol", "Timestamp"}
TARGET_WORKING = 331000
CHUNK = 200000


def label_from_filename(path: Path) -> str:
    stem = path.name.replace(".pcap_Flow.csv", "")
    return re.sub(r"\d+$", "", stem)


def file_rows(path: Path) -> int:
    out = subprocess.run(["wc", "-l", str(path)], capture_output=True, text=True, check=True)
    return int(out.stdout.split()[0]) - 1  # minus header


def sample_file(path: Path, frac: float, rng: np.random.Generator) -> pd.DataFrame:
    n = file_rows(path)
    k = max(1, int(round(n * frac)))
    k = min(k, n)
    keep = set(rng.choice(n, size=k, replace=False).tolist())
    parts = []
    offset = 0
    for chunk in pd.read_csv(path, chunksize=CHUNK, low_memory=False):
        idx = np.array([i for i in range(offset, offset + len(chunk)) if i in keep])
        if len(idx):
            parts.append(chunk.iloc[idx - offset])
        offset += len(chunk)
    if not parts:
        return pd.DataFrame()
    df = pd.concat(parts, ignore_index=True)
    df["label_orig"] = label_from_filename(path)
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, help="dir with flow-based/attack + flow-based/benign")
    ap.add_argument("--out", required=True, help="output dir for train/val/test.parquet")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    raw = Path(args.raw)
    files = sorted(raw.glob("flow-based/attack/**/*.csv")) + sorted(raw.glob("flow-based/benign/*.csv"))
    files = [f for f in files if f.name.endswith(".pcap_Flow.csv")]
    print(f"files: {len(files)}")
    total_rows = sum(file_rows(f) for f in files)
    print(f"total staged rows: {total_rows}")
    frac = TARGET_WORKING / total_rows
    print(f"sampling fraction: {frac:.5f}")

    rng = np.random.default_rng(args.seed)
    frames = []
    manifest = []
    first_cols = None
    for f in files:
        n = file_rows(f)
        manifest.append((str(f.relative_to(raw)), f.stat().st_size, n))
        df = sample_file(f, frac, rng)
        if first_cols is None:
            first_cols = list(df.columns)
        elif list(df.columns) != first_cols:
            raise SystemExit(f"COLUMN MISMATCH in {f}: {list(df.columns)} vs {first_cols}")
        frames.append(df)
        print(f"  {f.name}: {n} rows -> sampled {len(df)}")
    frame = pd.concat(frames, ignore_index=True)
    print(f"working set: {len(frame)} rows, columns: {len(frame.columns)}")
    print("label_orig counts (working set):")
    print(frame["label_orig"].value_counts().to_string())

    # Clean FIRST, on the full frame, exactly like the pipeline's step 1.
    n0 = len(frame)
    frame = frame.replace([np.inf, -np.inf], np.nan)
    frame = frame.dropna()
    print(f"after dropna: {len(frame)} rows (dropped {n0 - len(frame)} inf/NaN rows)")
    frame = frame.drop_duplicates()
    print(f"after dedupe: {len(frame)} rows (dropped {n0 - len(frame)} total)")
    frame = frame.reset_index(drop=True)

    # The Label column is 'NeedManualLabel' everywhere — verified on all
    # 127 files. Drop it AFTER dedupe, with the identifiers.
    assert set(frame["Label"].unique()) <= {"NeedManualLabel"}, frame["Label"].unique()[:5]
    label = harmonize_labels(frame["label_orig"])
    label_orig = frame["label_orig"]
    features = frame.drop(columns=[c for c in frame.columns if c in IDENTIFIERS or c in ("Label", "label_orig")])
    # Coerce features to numeric; rows that fail become NaN and are dropped.
    before = len(features)
    features = features.apply(pd.to_numeric, errors="coerce")
    bad = features.isna().any(axis=1)
    print(f"non-numeric feature rows dropped: {int(bad.sum())} of {before}")
    features, label, label_orig = features[~bad], label[~bad], label_orig[~bad]
    features = features.reset_index(drop=True)
    label = label.reset_index(drop=True)
    label_orig = label_orig.reset_index(drop=True)
    print(f"feature columns kept: {len(features.columns)}")
    print("harmonised label counts (working set):")
    print(label.value_counts().to_string())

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

    manifest_path = out / "file_manifest.tsv"
    with open(manifest_path, "w") as fh:
        fh.write("path\tsize_bytes\trows\n")
        for rel, size, rows in manifest:
            fh.write(f"{rel}\t{size}\t{rows}\n")
    print(f"manifest: {manifest_path} ({len(manifest)} files)")


if __name__ == "__main__":
    main()
