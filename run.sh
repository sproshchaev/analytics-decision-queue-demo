#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

python3 generate.py "$scratch/data"
cmp data/analysis.csv "$scratch/data/analysis.csv"
cmp data/blocks.csv "$scratch/data/blocks.csv"

python3 report.py data 2026-11-09 2026-11-16 > "$scratch/result.txt"
diff -u expected.txt "$scratch/result.txt"
python3 test_report.py
cat "$scratch/result.txt"
