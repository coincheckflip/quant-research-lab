# -*- coding: utf-8 -*-
"""
analyze_d.py — 트랙 D '결과 견제' (읽기 전용, 기록 안 함). 판정은 하지 않는다.
  · 합계(비용 0.15% / 0.30%) · 상위 3일 뺀 합계 · 롱/숏 · 진입 시간대
  · 챔피언 d001 대비: 새로 더해진 매매 / 밀려난 매매 / 같은 진입의 결과 차이 · 12달 중 챔피언보다 나은 달 수
사용: sh research/py.sh research/analyze_d.py h043_d1_pre_union_tp3 [...]
"""
import importlib.util
import os
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(__file__).resolve().parent
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402

CHAMP = os.environ.get("CHAMP") or H.champion()[0]   # 기본: 하네스가 정한 현재 챔피언. 이웃 값 점검은 CHAMP=d001_pc_union_tp3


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


def key(t):
    return (t["date"], t["side"], t["t_in"])


def main():
    by_day, days = H.data("full")
    base = H.base_trades("full")
    champ = load(CHAMP).run(by_day, days)
    ck = {key(t): t for t in champ}
    for name in sys.argv[1:]:
        tr = load(name).run(by_day, days)
        m = H.metrics(tr, days)
        print(f"\n=== 견제 {name} · full {len(days)}일 (기록 안 함) ===")
        print(f"  ② 기준선 {stat(base)}")
        print(f"  d001     {stat(champ)}")
        print(f"  이 가설  {stat(tr)}   [비용 0.30% 평균 {m['mean_cost2']:+.2f}R · 낙폭 {m['maxdd']:+.1f}R]")
        # 상위 3일 제외
        byd = defaultdict(float)
        for t in tr:
            byd[t["date"]] += t["R"]
        top = sorted(byd, key=lambda d: -byd[d])[:3]
        rest = [t for t in tr if t["date"] not in top]
        print(f"  상위 3일 제외({', '.join(str(d) for d in top)}): {stat(rest)}")
        # 롱/숏
        for s, nm in ((1, "롱"), (-1, "숏")):
            print(f"  {nm}: {stat([t for t in tr if t['side'] == s])}")
        # 시간대(진입 ET 분: m = 신호 봉 시작, 진입은 +5분)
        buckets = [(0, 60, "09:30~10:30"), (60, 120, "10:30~11:30"), (120, 180, "11:30~12:30"), (180, 270, "12:30~14:00"), (270, 400, "14:00~")]
        print("  진입 시간대: " + " | ".join(f"{nm} {stat([t for t in tr if a <= t['m'] + 5 < b])}" for a, b, nm in buckets if any(a <= t['m'] + 5 < b for t in tr)))
        # 챔피언 대비
        tk = {key(t): t for t in tr}
        new = [t for k, t in tk.items() if k not in ck]
        gone = [t for k, t in ck.items() if k not in tk]
        same = [(ck[k], tk[k]) for k in tk if k in ck]
        print(f"  챔피언 대비 새로 더해진 매매: {stat(new)}")
        print(f"  챔피언 대비 밀려난 매매:     {stat(gone)}")
        print(f"  같은 진입 {len(same)}회의 R 합 차이(이 가설−d001): {sum(a['R'] for _, a in same) - sum(c['R'] for c, _ in same):+.1f}R")
        # 달별
        mo = defaultdict(lambda: [0.0, 0.0])
        for t in tr:
            mo[(t["date"].year, t["date"].month)][0] += t["R"]
        for t in champ:
            mo[(t["date"].year, t["date"].month)][1] += t["R"]
        better = sum(1 for v in mo.values() if v[0] > v[1] + 1e-9)
        worse = sum(1 for v in mo.values() if v[0] < v[1] - 1e-9)
        print(f"  달별: 챔피언보다 나은 달 {better} · 못한 달 {worse} · 같은 달 {len(mo) - better - worse} (총 {len(mo)}달)")
        print("   " + "  ".join(f"{y}-{mm:02d}:{v[0]:+.1f}/{v[1]:+.1f}" for (y, mm), v in sorted(mo.items())))


if __name__ == "__main__":
    main()
