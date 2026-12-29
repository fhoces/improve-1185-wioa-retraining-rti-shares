#!/bin/bash
# Run code/extract.py over the seven files, two at a time. $1 = folder with the PIRL files, $2 = output folder for extracts.
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 NUMEXPR_MAX_THREADS=2 POLARS_MAX_THREADS=2
IN="$1"; OUT="$2"; mkdir -p "$OUT"; CODE="$(cd "$(dirname "$0")" && pwd)"
for y in 2017 2018 2019 2020 2021 2022 2023; do
  f=$(ls "$IN"/WIOAPerformanceRecords_PY${y}Q4_* 2>/dev/null | grep -v '\.done$' | head -1)
  [ -f "$f.done" ] || { echo "STOP: $y file missing or incomplete"; continue; }
  [ -f "$OUT/py$y.parquet" ] && continue
  echo "$y $f"
done | grep -v STOP | xargs -P 2 -n 2 sh -c 'python3 -I "'"$CODE"'/extract.py" "$1" "$0" "'"$OUT"'/py$0.parquet.part" && mv "'"$OUT"'/py$0.parquet.part" "'"$OUT"'/py$0.parquet"'
