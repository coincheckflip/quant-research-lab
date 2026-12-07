# -*- coding: utf-8 -*-
"""n_r3.py — m038 칼만 참고 알림 자료(R1④) + m039 큰 갭 날 오후 방향. 2026-10-13.
[결과 보기 전에 고정]
m038: 엔진 칼만 진입 KF_PB_S/F, KF_X_S/F (parts_kalman.py 그대로) · 시장가 · BAR2 손절 · 청산 TP3_120 (엔진 ② 와 같은 틀), 하루 첫 신호, 롱+숏. ② 비교용 PB2 같은 틀.
  표: 기간별 매매 수·승률·평균 %(= R × 손절폭)·주당 신호 수.
m039: D1 날(프리~09:59 중 |종가/전일종가−1| ≥5%, n_r2_catalog.csv) 중 11:59 봉 종가가 전일종가 대비 |x| ≥ 3% 인 날, 12:00 ET 시가에 x 방향 따라(H1)/반대(H2).
  비교용 대조군: D1 아닌 날 중 같은 조건(|x|≥3%)(C1/C2). 청산 E1·E2·E3 (n_r2.py 와 같음).
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "engine")); sys.path.insert(0, str(Path(__file__).parent))
from engine import data as ED, parts as P  # noqa
import n_r2 as R2  # noqa

A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
per = R2.per


def m038():
    days = ED.build(end=None, verbose=False)
    out = {}
    for nm in ("KF_PB_S", "KF_PB_F", "KF_X_S", "KF_X_F", "PB2"):
        rows = []
        for D in days:
            sg = P.ENTRIES[nm](D)
            if not sg:
                continue
            s = min(sg, key=lambda k: sg[k][0]); i5, ref = sg[s]
            f = P.fill(D, i5, s, "MKT")
            if f is None:
                continue
            j, e = f
            sd = P.stop_sd(D, i5, s, e, ref, "BAR2")
            if sd is None:
                continue
            res = P.sim(D, j, e, s, sd, i5)
            if res:
                rows.append((D.d, s, res["TP3_120"][0] * sd, res["TP3_120"][0] * sd + 0.0008 > 0.0299, sd))
        out[nm] = rows
    nd = {"앞": sum(1 for D in days if D.d <= A_END), "뒤": sum(1 for D in days if A_END < D.d <= B_END), "새": sum(1 for D in days if D.d > B_END)}
    for nm, rows in out.items():
        cells = []
        for p in ("앞", "뒤", "새"):
            x = [r for r in rows if per(r[0]) == p]
            rr = np.array([r[2] for r in x]) if x else np.array([])
            cells.append(f"{p} {R2.fmt(rr)} 도달{np.mean([r[3] for r in x]):.0%} 주당{len(x) / max(1, nd[p]) * 5:.1f}" if x else f"{p} 0회")
        print(nm, "|", " | ".join(cells), "| 평균손절폭", f"{np.mean([r[4] for r in rows]) * 100:.2f}%")


def m039():
    days = R2.load_days()
    cat = pd.read_csv(ROOT / "research/dd/n_r2_catalog.csv"); cat["d"] = pd.to_datetime(cat.d).dt.date
    d1 = dict(zip(cat.d, cat.d1max.abs() >= .05))
    res = {}
    for D in days:
        rth, pc = D["rth"], D["pc"]
        r = rth[rth.t == 719]
        if r.empty:
            continue
        x = float(r.close.iloc[0]) / pc - 1
        if abs(x) < .03:
            continue
        grp = "H" if d1.get(D["d"]) else "C"
        for k, sgn in ((1, 1), (2, -1)):
            for xn, (tp, sl, hold) in R2.EXITS.items():
                v = R2.run_trade(rth, 720, int(np.sign(x)) * sgn, tp, sl, hold)
                if v is not None:
                    res.setdefault((f"{grp}{k}", xn), []).append((D["d"], v))
    for key, v in sorted(res.items()):
        print(key, " | ".join(f"{p} {R2.fmt([r for d, r in v if per(d) == p])}" for p in ("앞", "뒤", "새")))


m038(); print("----"); m039()
