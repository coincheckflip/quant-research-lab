# -*- coding: utf-8 -*-
"""n_macro.py (m024) — 아직 안 쓴 거시 부품. 숫자 결과 보기 전 고정(2026-10-12):
전일값만(그날 이전 마지막 일봉 vs 그 전 일봉): VVIX 변화 ±3% · VIX9D/VIX 비율 ≥1.0(+)/≤0.90(−) · DXY ±0.5% · GOLD ±1% · TNX ±2% · SMH ±2%.
당일: UUP 09:30→진입 ±0.15%. 부호 +1=오르면 롱(F 따라) / R=반대. 진입 12:00·13:30 ET, 청산 (TP,SL)=(1,1.5)(2,2)(2,3) 15:55 강제, 비용 0.08%. 무작위 기준선(방향 동전 5회).
판정 = 앞·뒤 둘 다 평균>0, 각 20회+, 기준선 95선(5회 최고) 위."""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import own_lab as L0
import n_late as NL
ROOT = L0.ROOT; days = L0.load(); dts = [x["d"] for x in days]
def daily(n):
    d = pd.read_csv(ROOT / f"research/data_ext/daily/{n}.csv"); d["date"] = pd.to_datetime(d.date).dt.date
    return d.set_index("date").Close
D = {n: daily(n) for n in ("VVIX", "VIX9D", "VIX", "DXY", "GOLD", "TNX", "SMH")}
def prev_chg(n, d):
    s = D[n]; s = s[s.index < d]
    return s.iloc[-1] / s.iloc[-2] - 1 if len(s) > 2 else np.nan
def prev_val(n, d):
    s = D[n]; s = s[s.index < d]; return s.iloc[-1] if len(s) else np.nan
th = lambda v, t: 0 if not np.isfinite(v) else (1 if v >= t else -1 if v <= -t else 0)
FEAT = {"VVIX": lambda d: th(prev_chg("VVIX", d), .03), "TERM": lambda d: (lambda r: 0 if not np.isfinite(r) else 1 if r >= 1.0 else -1 if r <= .9 else 0)(prev_val("VIX9D", d) / prev_val("VIX", d)),
        "DXY": lambda d: th(prev_chg("DXY", d), .005), "GOLD": lambda d: th(prev_chg("GOLD", d), .01), "TNX": lambda d: th(prev_chg("TNX", d), .02), "SMH": lambda d: th(prev_chg("SMH", d), .02)}
SIG = {k: np.array([f(d) for d in dts]) for k, f in FEAT.items()}
u = pd.read_csv(ROOT / "toss_data/soxl_lab/UUP_1m.csv", usecols=["ts_utc", "open", "close"])
st = pd.to_datetime(u.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
u["d"] = st.dt.date; u["m"] = st.dt.hour * 60 + st.dt.minute - 570
ug = {d: g for d, g in u[(u.m >= 0) & (u.m < 390)].groupby("d")}
def uup(d, T):
    g = ug.get(d)
    if g is None or len(g) < 100: return 0
    a = g[g.m <= 5]; b = g[g.m <= T - 1]
    if len(a) == 0 or len(b) == 0: return 0
    return th(b.close.iloc[-1] / a.open.iloc[0] - 1, .0015)
TS = [150, 270]; EX = [(.01, .015), (.02, .02), (.02, .03)]; A_END, B_END = L0.A_END, L0.B_END
def run(T, sg, sign_fn):
    rs, ds = [], []
    for i, x in enumerate(days):
        j = int(np.searchsorted(x["m"], T)); s = sg(i, x)
        if s == 0 or j >= len(x["m"]) or x["m"][j] > T + 3: continue
        rs.append(sign_fn(s)); ds.append(x["d"])
    return rs, ds
res = []; names = list(SIG) + ["UUP"]
def S(name, T):
    if name == "UUP": return lambda i, x: uup(x["d"], T)
    return lambda i, x: SIG[name][i]
def evalone(name, T, mode, tp, sl, flip=None, g=None):
    rs, ds = [], []
    for i, x in enumerate(days):
        j = int(np.searchsorted(x["m"], T)); s = S(name, T)(i, x)
        if s == 0 or j >= len(x["m"]) or x["m"][j] > T + 3: continue
        if g is not None: s = int(g.choice([-1, 1]))
        elif mode == "R": s = -s
        rs.append(NL.sim(x, j, s, tp, sl)); ds.append(x["d"])
    return NL.seg(rs, ds) if len(rs) >= 40 else None
for n in names:
    for T in TS:
        for mode in ("F", "R"):
            for tp, sl in EX:
                r = evalone(n, T, mode, tp, sl)
                if r: res.append((n, T, mode, tp, sl) + (r[0][0], r[0][1], r[1][0], r[1][1]))
bm = []
for seed in range(5):
    g = np.random.default_rng(seed); b = -9
    for n in names:
        for T in TS:
            for tp, sl in EX:
                r = evalone(n, T, "F", tp, sl, g=g)
                if r and r[0][0] >= 20 and r[1][0] >= 20: b = max(b, min(r[0][1], r[1][1]))
    bm.append(b)
ok = [t for t in res if t[5] >= 20 and t[7] >= 20]; pas = [t for t in ok if t[6] > 0 and t[8] > 0]
print(f"조합 {len(res)} (20+ {len(ok)}) 둘 다>0 {len(pas)}"); print("기준선 최고:", " ".join(f"{100*b:+.2f}%" for b in bm))
for t in sorted(pas, key=lambda t: -min(t[6], t[8]))[:10]:
    print(f"{t[0]} T={t[1]} {t[2]} TP{t[3]*100:g}/SL{t[4]*100:g}: 앞 {t[5]}회 {100*t[6]:+.2f}% · 뒤 {t[7]}회 {100*t[8]:+.2f}%")
for n in names:
    for mode in ("F", "R"):
        q = [t for t in ok if t[0] == n and t[2] == mode]
        if q: print(f"  {n}-{mode}: 앞 {100*np.mean([t[6] for t in q]):+.2f}% 뒤 {100*np.mean([t[8] for t in q]):+.2f}% 평균매매수 앞 {np.mean([t[5] for t in q]):.0f} 뒤 {np.mean([t[7] for t in q]):.0f}")
