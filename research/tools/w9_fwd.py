# -*- coding: utf-8 -*-
"""w9_fwd.py — 관찰 W9 전진 채점 (queue_m.md 진행 갱신 W9 숫자 그대로: 13:00 ET 진입·직전 30분 |r|≥0.4%(SOXL 기준) 따라가기(Last30+)·수요일만(wd_wed)·익절 0.40σ·손절 0.75σ·15:55). 새 규칙 아님.
own_lab_s.py soxx|soxl 로 실행. n_forward.py 와 같은 준비 코드(n_search_run.prep) 사용."""
import sys
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = [sys.argv[0], "ridge"]
import n_search as N
import n_search_run as RUN
NEW0 = date(2026, 9, 23)
days, F, vch, R = RUN.prep()
dts = np.array([x["d"] for x in days])
sign = N.dir_rules(F[210], vch, 210)["Last30+"]; flt = N.filters(F[210], days, 210)["wd_wed"]
dc = np.array([x["c"][-1] for x in days]); ret = np.r_[np.nan, dc[1:] / dc[:-1] - 1]
ci = N.CB3.index((0.004, 0.0075, False, None))
ix = [i for i in range(21, len(days)) if sign[i] != 0 and flt[i] and np.isfinite(F[210]["j"][i])]
r = np.array([N.sim_scaled(days[i], int(F[210]["j"][i]), int(sign[i]), float(np.std(ret[i - 20:i], ddof=1)))[ci] for i in ix]); dd = dts[ix]
print("W9 Last30+·수요일·13:00·0.40σ/0.75σ/15:55  (마지막 날", dts[-1], ")")
for lab, m in (("앞", dd <= date(2025, 9, 30)), ("뒤", (dd > date(2025, 9, 30)) & (dd <= date(2026, 9, 22))), ("새", dd >= NEW0)):
    x = r[m]; print(f"   {lab}: {len(x)}회 평균 {100*x.mean() if len(x) else float('nan'):+.2f}% 승률 {100*(x>0).mean() if len(x) else float('nan'):.0f}%")
for i, v in zip(np.array(ix)[dd >= NEW0], r[dd >= NEW0]): print(f"      {dts[i]} {'롱' if sign[i] > 0 else '숏'} {100*v:+.2f}%")
