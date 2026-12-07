# -*- coding: utf-8 -*-
"""W5 조건 하나씩 빼기 (숫자 안 바꿈): IEF_am− 단독 / d5_dn 단독 / 반대 방향 / d5_up. 청산 = 0.40σ/0.75σ/15:00."""
import sys
from datetime import date
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = [sys.argv[0], "v7"]
import n_search as N, n_search_run as RUN
days, F, vch, R = RUN.prep()
dts = np.array([x["d"] for x in days]); nd = len(days)
d = N.dir_rules(F[150], vch, 150); f = N.filters(F[150], days, 150)
ci = N.CB3.index((0.004, 0.0075, False, 300)); T = 150
cases = {"W5 = IEF_am− & d5_dn": (d["IEF_am-"], f["d5_dn"]), "IEF_am− 단독(필터 없음)": (d["IEF_am-"], np.ones(nd, bool)),
         "IEF_am− & d5_up": (d["IEF_am-"], f["d5_up"]), "IEF_am+ & d5_dn (반대 방향)": (d["IEF_am+"], f["d5_dn"]),
         "d5_dn 단독 항상 롱": (np.ones(nd), f["d5_dn"]), "d5_dn 단독 항상 숏": (-np.ones(nd), f["d5_dn"]),
         "IEF 신호 있는 날 전체 항상 롱": (np.where(d["IEF_am-"] != 0, 1.0, 0.0), np.ones(nd, bool))}
print("| 변형 | 앞 | 뒤 | 새 날짜 |\n|---|---|---|---|")
for nm, (sg, fl) in cases.items():
    ok = (sg != 0) & fl & (np.arange(nd) >= 21) & np.isfinite(R[(T, 1)][:, 0])
    ix = np.flatnonzero(ok); r = np.array([R[(T, int(sg[i]))][i][ci] for i in ix]); dd = dts[ix]
    c = lambda m: f"{int(m.sum())}회 {100*r[m].mean():+.2f}% 승률 {100*(r[m]>0).mean():.0f}%" if m.any() else "0"
    print(f"| {nm} | {c(dd <= date(2025,9,30))} | {c((dd > date(2025,9,30)) & (dd <= date(2026,9,22)))} | {c(dd > date(2026,9,22))} |")
# IEF 데이터 점검
oth = N.load_other("IEF"); n = sum(1 for x in days if x["d"] in oth); print("IEF 데이터가 있는 거래일:", n, "/", nd)
