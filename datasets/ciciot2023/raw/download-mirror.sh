#!/bin/bash
# Download the CICIoT2023 HF mirror parquet files into this folder.
# Source: https://huggingface.co/datasets/singhsachin82736/CIC-IoT-2023-neto-full
# Total ~1.63 GB. Sizes are checked after download; re-run to resume.
set -e
BASE="https://huggingface.co/datasets/singhsachin82736/CIC-IoT-2023-neto-full/resolve/main/random_3way"
cd "$(dirname "$0")"
dl() { # $1 = remote name, $2 = expected bytes
  curl -L -C - -o "$1" "$BASE/$1"
  actual=$(stat -c%s "$1")
  if [ "$actual" != "$2" ]; then
    echo "SIZE MISMATCH: $1 is $actual bytes, expected $2" >&2
    exit 1
  fi
  echo "OK: $1 ($actual bytes)"
}
dl train-00000-of-00001.parquet 1302263473
dl test-00000-of-00001.parquet 162741382
dl validation-00000-of-00001.parquet 162773722
echo "All three mirror files downloaded and size-checked."
