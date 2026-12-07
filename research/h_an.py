# -*- coding: utf-8 -*-
"""research/h_an.py — 트랙 H 결과 견제 (판정 뒤에 돌리는 읽기 전용 분석). 사용: sh research/py.sh research/h_an.py h101_pb_limit"""
import importlib.util
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H   # noqa: E402
import lib_h as LH    # noqa: E402
import h_common as C  # noqa: E402


def load(name):
    p = Path(__file__).resolve().parent / "tests" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def summ(xs, label):
    if not xs:
        print(f"  {label}: 0회")
        return
    print(f"  {label}: {len(xs)}회 평균 {st.mean(xs):+.2f}R 합계 {sum(xs):+.1f}R 승률 {sum(1 for x in xs if x > 0) / len(xs):.0%}")


def main(name):
    m = load(name)
    tr = C.run_oos(m.day_trades)
    R = [t["R"] for t in tr]
    print(f"[{name}] {len(tr)}회 합계 {sum(R):+.1f}R 평균 {st.mean(R):+.2f}R")
    byd = defaultdict(float)
    for t in tr:
        byd[t["date"]] += t["R"]
    top3 = sorted(byd.values(), reverse=True)[:3]
    print(f"  상위 3일 {sum(top3):+.1f}R → 뺀 합계 {sum(R) - sum(top3):+.1f}R")
    c30 = [LH.R_at_cost(t, 0.003, LH.COST_H) for t in tr]
    print(f"  비용 0.30% 평균 {st.mean(c30):+.2f}R 합계 {sum(c30):+.1f}R · 비용 0.16% 합계 {sum(LH.R_at_cost(t, 0.0016, LH.COST_H) for t in tr):+.1f}R")
    summ([t["R"] for t in tr if t["side"] > 0], "롱")
    summ([t["R"] for t in tr if t["side"] < 0], "숏")
    why = defaultdict(list)
    for t in tr:
        why[t["why"]].append(t["R"])
    print("  청산: " + " · ".join(f"{k} {len(v)}회 {sum(v):+.1f}R" for k, v in why.items()))
    hr = defaultdict(list)
    for t in tr:
        hr[9 + (30 + t["m"]) // 60].append(t["R"])
    print("  진입 시간대(주문 시각 ET 시): " + " · ".join(f"{k}시 {len(v)}회 {sum(v):+.1f}R" for k, v in sorted(hr.items())))
    q = defaultdict(list)
    for t in tr:
        q[(t["date"].year, (t["date"].month - 1) // 3 + 1)].append(t["R"])
    print("  분기별: " + " · ".join(f"{y}Q{k} {len(v)}회 {sum(v):+.1f}R" for (y, k), v in sorted(q.items())))
    base = {t["date"]: LH.R_at_cost(t, LH.COST_H) for t in H.base_trades("oos")}
    mine = {t["date"] for t in tr}
    miss = [r for d, r in base.items() if d not in mine]
    both = [(base[d], t["R"]) for t in tr for d in [t["date"]] if d in base]
    summ(miss, "② 가 매매했지만 이 가설은 안 한 날(② 의 R)")
    if both:
        print(f"  둘 다 매매한 날 {len(both)}일: ② 합계 {sum(a for a, _ in both):+.1f}R 이 가설 {sum(b for _, b in both):+.1f}R")
    only = [t["R"] for t in tr if t["date"] not in base]
    summ(only, "이 가설만 매매한 날")


if __name__ == "__main__":
    main(sys.argv[1])
