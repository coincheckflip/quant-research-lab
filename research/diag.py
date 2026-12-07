# -*- coding: utf-8 -*-
"""결과 견제용 보조 스크립트 (판정과 무관, 읽기 전용). 사용: python research/diag.py hNNN_x [disc|hold]
잠근 가설 파일의 run() 을 그대로 불러 거래 목록을 만들고 견제 4가지를 출력한다."""
import importlib.util
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402

name = sys.argv[1]
period = sys.argv[2] if len(sys.argv) > 2 else "disc"
path = Path(__file__).resolve().parent / "tests" / f"{name}.py"
H.guard(path)
spec = importlib.util.spec_from_file_location(name, path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
by_day, days = H.data(period)
tr = mod.run(by_day, days)
base, _ = H.baseline(period)


def wr(x):
    return sum(v > 0 for v in x) / len(x) if x else float("nan")


def line(tag, x):
    if not x:
        print(f"   {tag:<22} 0회")
        return
    print(f"   {tag:<22} {len(x):>3}회 승률 {wr(x):.0%} 평균 {st.mean(x):+.2f}R")


R = [t["R"] for t in tr]
print(f"[{name}] {period} {len(tr)}회 승률 {wr(R):.0%} 평균 {st.mean(R):+.2f}R")
R30 = [t["R"] - 0.0015 / t["sd"] for t in tr]
line("비용 0.30%", R30)
byd = {}
for t in tr:
    byd[t["date"]] = byd.get(t["date"], 0) + t["R"]
top = set(sorted(byd, key=byd.get, reverse=True)[:3])
line("상위 3일 제외", [t["R"] for t in tr if t["date"] not in top])
line("롱", [t["R"] for t in tr if t["side"] > 0])
line("숏", [t["R"] for t in tr if t["side"] < 0])
for a, b in ((0, 60), (60, 120), (120, 150), (150, 999)):
    line(f"신호 {a:>3}~{b:<3}분", [t["R"] for t in tr if a <= t["m"] < b])
bk = {(str(t["date"]), t["side"]) for t in base}
# ② 기준선과 같은 날·방향 매매 vs 새로 더해진 매매
new = [t["R"] for t in tr if (str(t["date"]), t["side"]) not in bk]
old = [t["R"] for t in tr if (str(t["date"]), t["side"]) in bk]
line("②와 같은 날·방향", old)
line("새로 더해진 매매", new)
why = {}
for t in tr:
    why[t["why"]] = why.get(t["why"], 0) + 1
print("   청산 사유", why)
