# -*- coding: utf-8 -*-
"""
research/eye/structure_check.py — 후보 규칙의 분기별 성적과 일 단위 블록 부트스트랩 (두 해 합산, 2026-10-15)
  python research/eye/structure_check.py yNNN_이름 [...]
 · 분기별: 두 해(old+full)를 3개월씩 나눠 매매 수·합계 R·평균 R, 양수 분기 수
 · 부트스트랩: 거래일을 복원추출(같은 날 매매는 묶음)해 합계 R/평균 R 의 5%·중앙·95%, 그리고 같은 resample 에서 ② 대비 우위 비율
"""
import importlib, random, statistics as st, sys
from collections import defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests")); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402


def trades_two_years(name):
    m = importlib.import_module(name)
    out = []
    for per in ("old", "full"):
        by_day, days = H.data(per)
        tr, *_ = m.run(by_day, days, H.all_days("SOXL")[1])
        out += tr
    return out


def base_two_years():
    return H.base_trades("old") + H.base_trades("full")


def quarter(d):
    return (d.year, (d.month - 1) // 3 + 1)


def report(name, tr, base):
    byq = defaultdict(list)
    for t in tr:
        byq[quarter(t["date"])].append(t["R"])
    bq = defaultdict(list)
    for t in base:
        bq[quarter(t["date"])].append(t["R"])
    L = [f"## {name} — 두 해 합산 {len(tr)}회 합 {sum(t['R'] for t in tr):+.1f}R 평균 {st.mean(t['R'] for t in tr):+.2f}R (② {len(base)}회 합 {sum(t['R'] for t in base):+.1f}R)", "", "| 분기 | 매매 | 합 R | 평균 R | ② 합 R |", "|---|---|---|---|---|"]
    pos = 0
    for q in sorted(set(byq) | set(bq)):
        v = byq.get(q, [])
        pos += sum(v) > 0
        L.append(f"| {q[0]}-Q{q[1]} | {len(v)} | {sum(v):+.1f} | {(st.mean(v) if v else 0):+.2f} | {sum(bq.get(q, [])):+.1f} |")
    L.append(f"\n양수 분기 {pos} / {len(set(byq))}")
    days = sorted({t["date"] for t in tr} | {t["date"] for t in base})
    byd, bbd = defaultdict(list), defaultdict(list)
    for t in tr:
        byd[t["date"]].append(t["R"])
    for t in base:
        bbd[t["date"]].append(t["R"])
    random.seed(3)
    sums, means, win = [], [], 0
    for _ in range(4000):
        pick = [random.choice(days) for _ in days]
        a = [r for d in pick for r in byd.get(d, [])]
        b = [r for d in pick for r in bbd.get(d, [])]
        sums.append(sum(a)); means.append(st.mean(a) if a else 0); win += sum(a) > sum(b)
    sums.sort(); means.sort()
    L.append(f"일 블록 부트스트랩(4000회): 합계 R 5% {sums[200]:+.1f} · 중앙 {sums[2000]:+.1f} · 95% {sums[3800]:+.1f} / 평균 R 5% {means[200]:+.2f} · 95% {means[3800]:+.2f} / 합계가 0 이하일 비율 {sum(s <= 0 for s in sums) / 40:.1f}% / ② 합계보다 클 비율 {win / 40:.0f}%")
    return "\n".join(L)


if __name__ == "__main__":
    base = base_two_years()
    for n in sys.argv[1:]:
        print(report(n, trades_two_years(n), base)); print()
