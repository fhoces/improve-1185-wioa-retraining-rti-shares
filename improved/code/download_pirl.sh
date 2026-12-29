#!/bin/bash
# Download the seven WIOA PIRL public use files (PY2017 Q4 to PY2023 Q4) from dol.gov to the folder given as $1.
# Two at a time. Each file: name, bytes, sha256, address, UTC time to $1/downloads.tsv.
D="$1"; mkdir -p "$D"
B=https://www.dol.gov/sites/dolgov/files
urls=(
"$B/eta/performance/pdfs/PY2017/WIOAPerformanceRecords_PY2017Q4_Public_csv.gz"
"$B/eta/performance/pdfs/PY2018/WIOAPerformanceRecords_PY2018Q4_Public_csv.gz"
"$B/eta/performance/pdfs/PY2019/WIOAPerformanceRecords_PY2019Q4_Public_csv.gz"
"$B/eta/performance/pdfs/PY2020/WIOAPerformanceRecords_PY2020Q4_Public_csv.gz"
"$B/ETA/Performance/pdfs/PY2021/WIOAPerformanceRecords_PY2021Q4_PUBLIC_csv.gz"
"$B/ETA/Performance/pdfs/PY2022/WIOAPerformanceRecords_PY2022Q4_Public_csv.gz"
"$B/ETA/Performance/pdfs/PY2023/Q4/WIOAPerformanceRecords_PY2023Q4_PUBLIC.csv"
)
one() {
  u="$1"; f="$D/$(basename "$u")"
  if [ -f "$f.done" ]; then return; fi
  curl -s -f -A curl/8 --retry 3 --retry-delay 20 -C - -o "$f" "$u" || { echo "FAILED $u" >> "$D/downloads.log"; return; }
  h=$(shasum -a 256 "$f" | cut -d' ' -f1); s=$(stat -f %z "$f")
  printf "%s\t%s\t%s\t%s\t%s\n" "$(basename "$f")" "$s" "$h" "$u" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$D/downloads.tsv"
  touch "$f.done"
}
export -f one; export D
printf "%s\n" "${urls[@]}" | xargs -P 2 -I{} bash -c 'one "{}"'
echo ALLDONE >> "$D/downloads.log"
