# -*- coding: utf-8 -*-
"""
analyze_e.py — 트랙 E '결과 견제' (읽기 전용, 기록 안 함). 판정은 하지 않는다.
  full·과거 1년 각각: 합계 · 상위 3일 뺀 합계 · 롱/숏 · 청산 방식 · 진입 시간대 · 월별 플러스 달 수
사용: sh research/py.sh research/analyze_e.py e001_orb15 [...]
"""
import importlib.util
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(__file__).resolve().parent
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402


def load(name):
    p = RES / "tests" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def stat(tr):
    R = [t["R"] for t in tr]
    if not R:
        return "   0회"
    return f"{len(R):>3}회 승률 {sum(r > 0 for r in R) / len(R):>4.0%} 평균 {st.mean(R):+.2f}R 합계 {sum(R):+6.1f}R"


def block(label, tr, days):
    m = H.metrics(tr, days) if tr else None
    print(f"  [{label}] {stat(tr)}" + (f"  (비용0.3% 평균 {m['mean_cost2']:+.2f}R · 낙폭 {m['maxdd']:+.1f}R)" if m else ""))
    if not tr:
        return
    byd = defaultdict(float)
    for t in tr:
        byd[t["date"]] += t["R"]
    top = sorted(byd, key=lambda d: -byd[d])[:3]
    print(f"     상위 3일 제외: {stat([t for t in tr if t['date'] not in top])}  ({', '.join(str(d) for d in top)})")
    print("     롱: " + stat([t for t in tr if t["side"] > 0]) + "\n     숏: " + stat([t for t in tr if t["side"] < 0]))
    print("     청산: " + " | ".join(f"{w} {stat([t for t in tr if t['why'] == w])}" for w in sorted({t['why'] for t in tr})))
    bk = [(0, 30, "~10:00"), (30, 90, "10:00~11:00"), (90, 180, "11:00~12:30"), (180, 270, "12:30~14:00"), (270, 400, "14:00~")]
    print("     진입 시간대: " + " | ".join(f"{nm} {stat([t for t in tr if a <= t['m'] < b])}" for a, b, nm in bk if any(a <= t['m'] < b for t in tr)))
    mo = defaultdict(float)
    for t in tr:
        mo[(t["date"].year, t["date"].month)] += t["R"]
    print(f"     월별: 플러스 {sum(v > 0 for v in mo.values())}/{len(mo)}달")


def main():
    by_day, days = H.data("full")
    _, days_o = H.data("old")
    for name in sys.argv[1:]:
        m = load(name)
        print(f"\n=== 견제 {name} (기록 안 함) ===")
        block("full", m.run(by_day, days), days)
        block("과거1년", m.run(by_day, days_o), days_o)


if __name__ == "__main__":
    main()
