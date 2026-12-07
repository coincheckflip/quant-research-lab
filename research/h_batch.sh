#!/bin/sh
# 사용: sh research/h_batch.sh "묶음 설명" h109_x h110_y ...  (잠금 → 판정 한 번 → 견제 출력). 잠그기 전에 smoke 로 오류 확인을 끝낸다.
note="$1"; shift
for f in "$@"; do python3 research/harness.py lock research/tests/$f.py "$note $f" 2>&1 | tail -1; done
for f in "$@"; do
  sh research/py.sh research/tests/$f.py 2>&1 | grep -v "봉 시각" > research/reports/raw/$f.txt
  sh research/py.sh research/h_an.py $f 2>&1 | grep -v "봉 시각" > research/reports/raw/${f}_an.txt
  echo "=== $f"; sed -n 1,3p research/reports/raw/$f.txt; sed -n 4,5p research/reports/raw/$f.txt; sed -n 10,18p research/reports/raw/$f.txt | grep -E "판정|2%"; cat research/reports/raw/${f}_an.txt
done
