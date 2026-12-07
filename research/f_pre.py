# -*- coding: utf-8 -*-
"""사후 진단(판정·가설에 쓰지 않음): 근접 후보 규칙을 oos 이전 구간(2024-10~2025-03)에서도 계산해 '② 틀의 우위가 시기 한정인가' 를 본다.
사용: sh research/py.sh research/f_pre.py"""
import statistics as st
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
import lib_wf as WF  # noqa: E402
import f_common as FC  # noqa: E402

A, B = date(2024, 10, 14), date(2025, 3, 31)


def line(n, tr):
    R = [t["R"] for t in tr]
    return f"{n:<26} {len(R):>3}회 평균 {st.mean(R):+.2f}R 합계 {sum(R):+.1f}R" if R else f"{n:<26} 0회"


by, days = WF.all_period_days()
pre = [d for d in days if A <= d <= B]
for name in ("f052_volscaled_pullback", "f057_volscaled_pb_atr20"):
    m = WF.load_module(name)
    tr = []
    for d in pre:
        tr += m.day_trades(by, d)
    print(line(name, tr))
pool = FC.load_pool()
d001 = [t for t in pool["d001_pc_union_tp3"] if A <= t["date"] <= B]
print(line("d001 (원본)", d001))
print(line("h012 (원본)", [t for t in pool["h012_pc_union_tp2"] if A <= t["date"] <= B]))
# d001 쿨다운(f040 규칙) 을 같은 기간에 적용
tr = sorted(pool["d001_pc_union_tp3"], key=lambda t: t["t_in"])
cool = []
for k, t in enumerate(tr):
    if not (A <= t["date"] <= B):
        continue
    prev = [x for x in tr[:k] if x["t_out"] <= t["t_in"]][-2:]
    if len(prev) == 2 and all(x["R"] < 0 for x in prev):
        continue
    cool.append(t)
print(line("d001 + 쿨다운(f040 규칙)", cool))
# d001 + 50일선(f011 규칙)
import lib_ta as T  # noqa: E402
f11 = []
for t in d001:
    sma, pc = T.daily_sma(t["date"], 50), T.prev_ohlc(t["date"])
    if sma is not None and pc is not None and (t["side"] > 0) == (pc["c"] > sma):
        f11.append(t)
print(line("d001 + 50일선(f011 규칙)", f11), "※ 50일 이력 부족으로 초반 일부 제외")
