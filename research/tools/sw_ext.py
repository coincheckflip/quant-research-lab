# -*- coding: utf-8 -*-
"""sw_ext.py — SW (B) 연장시간 반영: 토스 SOXL 1분봉(프리 04:00~09:30·애프터 16:00~20:00 ET)이 있는 2024-10~ 기간의 SW 매매에 대해
(B1) 5분 마감 종가 기준 손절: 진입 후 연장 시간 5분봉 종가가 손절선을 닿으면 그 종가에 청산 (프리마켓 고저는 오염이라 종가만) / (B2) 닿으면 즉시(1분봉 저가·고가, 오염 가능, 참고) 를 (A) 결과와 비교.
(A) = sw_run.py 결과(정규장 시가 갭 체결). 매매 = research/sw/sw_results.json 의 진입일·방향·청산일, 손절 % 는 규칙별(S1 6% S3·S4 5% S5·S2 8%; S6 은 가변이라 제외)."""
import json, numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
R = json.load(open(ROOT / "research/sw/sw_results.json"))
df = pd.read_csv(ROOT / "toss_data/soxl_lab/SOXL_1m.csv", usecols=["ts_utc", "open", "high", "low", "close"], encoding="utf-8-sig")
st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
df["t"] = st; df["d"] = st.dt.date; df["m"] = st.dt.hour * 60 + st.dt.minute
STOP = {"S1": .06, "S3": .05, "S4": .05, "S5": .08, "S2": .08}
COST, FUND = 0.0008, 0.0003
by = {d: x.reset_index(drop=True) for d, x in df.groupby("d")}
dkeys = sorted(by)
def reg_open(d):
    x = by.get(d); 
    if x is None: return None
    r = x[(x.m >= 570) & (x.m < 960)]
    return float(r.open.iloc[0]) if len(r) else None
print("(B) 연장시간 손절 — 2024-10-07 이후 진입 매매 (A=정규장 갭 체결, B1=연장 5분 종가 기준, B2=연장 1분 닿으면 즉시[오염 가능])")
for nm in ["S1·X·a 2박", "S1·X·b 5일선", "S1·X·c +10/-6", "S3·X·2박", "S4·X·1박", "S5·X·종가>5일선", "S2·X·한방향 멈춤"]:
    stop = STOP[nm[:2]]; rows = []
    for (d_in, side, ret, nights, liq, over, d_out) in R[nm]:
        di = pd.Timestamp(d_in).date(); do = pd.Timestamp(d_out).date()
        if di < pd.Timestamp("2024-10-07").date() or do > dkeys[-2]: continue
        e = reg_open(di)
        if e is None: continue
        stp = e * (1 - side * stop)
        b1 = b2 = None
        for dd in [k for k in dkeys if di <= k <= do]:
            x = by[dd]
            ext = x[((x.m >= 960) & (x.m < 1200)) | ((x.m >= 240) & (x.m < 570))]
            if dd == di: ext = ext[ext.m >= 960]                       # 진입일은 애프터만
            if dd == do: ext = ext[ext.m < 570]                        # 청산일은 프리만(정규장 이후는 청산 끝)
            if not len(ext): continue
            c5 = ext.groupby(ext.m // 5).close.last()
            hit1 = c5[(c5 <= stp) if side > 0 else (c5 >= stp)]
            if b1 is None and len(hit1): b1 = float(hit1.iloc[0])
            hit2 = ext[(ext.low <= stp) if side > 0 else (ext.high >= stp)]
            if b2 is None and len(hit2): b2 = float(stp) if True else None
        ra = ret
        rb1 = side * (b1 / e - 1) - COST - FUND if b1 is not None else ra
        rb2 = side * (b2 / e - 1) - COST - FUND if b2 is not None else ra
        rows.append((ra, rb1, rb2, b1 is not None, b2 is not None))
    if not rows: print(f"  {nm}: 0회"); continue
    a = np.array(rows, float)
    print(f"  {nm}: {len(rows)}회 | A 평균 {a[:,0].mean()*100:+.2f}% | B1(종가기준) {a[:,1].mean()*100:+.2f}% 연장시간 손절 {int(a[:,3].sum())}번 | B2(닿으면 즉시) {a[:,2].mean()*100:+.2f}% {int(a[:,4].sum())}번 | A 최악 {a[:,0].min()*100:+.1f}% B1 최악 {a[:,1].min()*100:+.1f}%")
