# -*- coding: utf-8 -*-
"""n_w5null.py — m031. W5(IEF_am−&5일하락, 12:00, 0.40σ/0.75σ/15:00) 와 같은 날·같은 청산에서 방향만 동전 던지기 2000번 → 우연 분포. 숫자 고정, 변경 없음."""
import sys
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = [sys.argv[0], "ridge"]
import n_search as N, n_search_run as RUN
days, F, vch, R = RUN.prep(); dts = np.array([x["d"] for x in days])
dc = np.array([x["c"][-1] for x in days]); ret = np.r_[np.nan, dc[1:] / dc[:-1] - 1]
ci = N.CB3.index((0.004, 0.0075, False, 300))
sign = N.dir_rules(F[150], vch, 150)["IEF_am-"]; flt = N.filters(F[150], days, 150)["d5_dn"]
ix = [i for i in range(21, len(days)) if sign[i] != 0 and flt[i] and np.isfinite(F[150]["j"][i])]
sg = {s: np.array([N.sim_scaled(days[i], int(F[150]["j"][i]), s, float(np.std(ret[i-20:i], ddof=1)))[ci] for i in ix]) for s in (1, -1)}
act = np.where(sign[ix] > 0, sg[1], sg[-1]); d = dts[ix]
rng = np.random.default_rng(7)
for lab, m in (("앞", d <= date(2025,9,30)), ("뒤", (d > date(2025,9,30)) & (d <= date(2026,9,22)))):
    n = m.sum(); a = act[m].mean()
    sims = np.array([np.where(rng.random(n) < .5, sg[1][m], sg[-1][m]).mean() for _ in range(2000)])
    print(f"{lab}: {n}회 실제 {100*a:+.2f}% · 동전 평균 {100*sims.mean():+.2f}% 95선 {100*np.quantile(sims,.95):+.2f}% 99선 {100*np.quantile(sims,.99):+.2f}% · 실제 이상 비율 {100*(sims>=a).mean():.2f}% · 롱고정 {100*sg[1][m].mean():+.2f}% 숏고정 {100*sg[-1][m].mean():+.2f}%")
