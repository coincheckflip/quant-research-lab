# -*- coding: utf-8 -*-
"""x2_lab.py — 트랙 X ② QQQ(지수 ETF) 장중 탐색 (queue_m.md 트랙 X '순서 ②': QQQ/TQQQ·SPY — 토스 QQQ 1분봉 2024-10~). 숫자는 결과 보기 전 고정(2026-10-14).
매매 = QQQ 가격 ×3 (TQQQ·3배 선물 근사) − 왕복 0.08%(노셔널). 진입 = 정규장 30분 간격 시각(10:00~14:30 ET 분 단위 30..300)의 1분봉 시가, 신호는 직전 완성 봉만. 청산: 익절 {0.33, 0.50, 0.67}% (QQQ 가격 = 3배 1.0/1.5/2.0%) × 손절 {0.25, 0.33, 0.50}% (3배 0.75/1.0/1.5%) × 보유 {60분, 120분, 15:55}, 같은 분 손절·익절 둘 다면 손절 → 27조합.
방향 규칙 11 × (따라·반대) = 22: mom30(|직전 30분|≥0.15%) · mom60(≥0.25%) · sinceopen(시가 대비 ≥0.4%) · vwap(±0.10%) · pdhl(전일 고가 위 롱·저가 아래 숏) · rpos(당일 범위 위치 >0.8 롱·<0.2 숏, 최소 30분 경과) ·
  orb(09:30~10:00 범위 이탈) · gap(시가 갭 ≥0.4% 방향) · rsi2(5분봉 RSI(2) <10 롱·>90 숏) · vsurge(직전 30분 거래량 ≥ 직전 20일 같은 시각×2, 그 방향) · lead(NVDA 직전 30분 ±0.3%).
필터 10: 없음 · 변동성 높음/낮음(전일 범위 ≷ 직전 20일 평균) · 상승/하락 추세(전일 종가 ≷ 20일 평균) · 시간대 3(10:00~12:00 / 12:00~14:00 / 14:00~15:00) · 월~목 / 금.
[2026-10-14 정정] 첫 실행에서 m=30 진입의 직전 30분 수익률이 cl[m-31]=cl[-1](그날 마지막 종가)을 써서 미래 정보가 섞인 버그 → 시가 기준으로 고쳐 다시 돌림(첫 실행의 승률 71~83%·+0.7%/회는 이 버그의 산물).
판정: 앞(~2025-09-30)·뒤(2025-10-01~2026-09-22) 각 200회+ 이고 둘 다 평균 > 0 → 후보. 새 = 2026-09-23~. 무작위 기준선: 방향 동전 5회. C0 = 진입 시각마다 동전 방향."""
import sys, json
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
COST = 0.0008; K = 3
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
TPS = (0.0033, 0.005, 0.0067); SLS = (0.0025, 0.0033, 0.005); HOLDS = (60, 120, 385)
ENTRIES = list(range(30, 301, 30))
def load(n):
    df = pd.read_csv(ROOT / f"toss_data/soxl_lab/{n}_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"], encoding="utf-8-sig")
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date; df["m"] = st.dt.hour * 60 + st.dt.minute - 570
    df = df[(df.m >= 0) & (df.m < 390)]
    out = {}
    for d, x in df.groupby("d"):
        if len(x) >= 380 and x.m.iloc[0] == 0:
            x = x.set_index("m").reindex(range(390)).ffill()
            out[d] = {k: x[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume")}
    return out
Q = load("QQQ"); NV = load("NVDA")
ds = sorted(Q); idx = {d: i for i, d in enumerate(ds)}
rng = np.random.default_rng(23)
def vol_prof(d, i):
    prev = [Q[ds[q]]["volume"] for q in range(max(0, i - 20), i)]
    return np.mean(prev, axis=0) if len(prev) >= 10 else None
rows = []     # 진입 하나: dict(d, m, feat…, res{(s,tp,sl,hold): ret})
for i, d in enumerate(ds):
    if i < 21: continue
    x = Q[d]; pc = Q[ds[i - 1]]["close"][-1]; ph = Q[ds[i - 1]]["high"].max(); pl = Q[ds[i - 1]]["low"].min()
    vp = vol_prof(d, i); o0 = x["open"][0]
    rng20 = np.mean([(Q[ds[q]]["high"].max() - Q[ds[q]]["low"].min()) / Q[ds[q]]["close"][-1] for q in range(i - 20, i)])
    prng = (ph - pl) / pc; ma20 = np.mean([Q[ds[q]]["close"][-1] for q in range(i - 20, i)])
    cl = x["close"]; c5 = cl[4::5]; dd = np.diff(c5, prepend=np.nan); up = pd.Series(np.clip(dd, 0, None)).ewm(alpha=.5, adjust=False).mean(); dn = pd.Series(np.clip(-dd, 0, None)).ewm(alpha=.5, adjust=False).mean()
    rsi5 = (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
    tp_ = (x["high"] + x["low"] + x["close"]) / 3; vw = np.cumsum(tp_ * x["volume"]) / np.maximum(np.cumsum(x["volume"]), 1)
    nvc = NV.get(d, {}).get("close")
    for m in ENTRIES:
        e = x["open"][m]; f = {}
        f["r30"] = cl[m - 1] / (cl[m - 31] if m >= 31 else o0) - 1; f["r60"] = cl[m - 1] / cl[max(0, m - 61)] - 1 if m >= 61 else np.nan
        f["so"] = cl[m - 1] / o0 - 1; f["vw"] = cl[m - 1] / vw[m - 1] - 1
        f["pd"] = 1 if cl[m - 1] > ph else (-1 if cl[m - 1] < pl else 0)
        hh, ll = x["high"][:m].max(), x["low"][:m].min(); f["rp"] = (cl[m - 1] - ll) / max(hh - ll, 1e-9)
        orh, orl = x["high"][:30].max(), x["low"][:30].min(); f["orb"] = 1 if cl[m - 1] > orh else (-1 if cl[m - 1] < orl else 0)
        f["gap"] = o0 / pc - 1
        k5 = (m // 5) - 1; f["rsi"] = rsi5[k5] if k5 >= 0 else np.nan
        v30 = x["volume"][m - 30:m].sum(); b30 = vp[m - 30:m].sum() if vp is not None else np.nan; f["vs"] = v30 / b30 if b30 and b30 > 0 else np.nan
        f["lead"] = nvc[m - 1] / (nvc[m - 31] if m >= 31 else NV[d]["open"][0]) - 1 if nvc is not None else np.nan
        flt = {"없음": True, "변동성높음": prng >= rng20, "변동성낮음": prng <= rng20, "상승추세": pc > ma20, "하락추세": pc < ma20,
               "10~12": m < 150, "12~14": 150 <= m < 270, "14~15": m >= 270, "월~목": d.weekday() < 4, "금": d.weekday() == 4}
        # 결과: 롱/숏 각 27조합
        res = {}
        for hold in HOLDS:
            end = min(m + hold, 385) if hold < 385 else 385
            hi = x["high"][m:end]; lo = x["low"][m:end]
            for s in (1, -1):
                for tp in TPS:
                    tgt = e * (1 + s * tp * 1.0)
                    t_tp = np.argmax((hi >= tgt) if s > 0 else (lo <= tgt)) if ((hi >= tgt) if s > 0 else (lo <= tgt)).any() else 10 ** 6
                    for sl in SLS:
                        stp = e * (1 - s * sl)
                        hit = (lo <= stp) if s > 0 else (hi >= stp)
                        t_sl = np.argmax(hit) if hit.any() else 10 ** 6
                        if min(t_tp, t_sl) < 10 ** 6:
                            r = -sl if t_sl <= t_tp else tp
                        else:
                            r = s * (x["open"][end] / e - 1) if end < 390 else s * (cl[-1] / e - 1)
                        res[(s, tp, sl, hold)] = K * r - COST
        rows.append((d, m, f, flt, res))
print("진입 수", len(rows), "일수", len(ds))
P = np.array([0 if r[0] <= A_END else (1 if r[0] <= B_END else 2) for r in rows])
EX = [(tp, sl, h) for tp in TPS for sl in SLS for h in HOLDS]
RES = {ex: {s: np.array([r[4][(s,) + ex] for r in rows]) for s in (1, -1)} for ex in EX}
nrow = len(rows)
def sg(a, th): return np.where(a >= th, 1, np.where(a <= -th, -1, 0))
F = lambda k: np.array([r[2][k] for r in rows], float)
S = {"mom30": sg(np.nan_to_num(F("r30")), .0015), "mom60": sg(np.nan_to_num(F("r60")), .0025), "sinceopen": sg(np.nan_to_num(F("so")), .004), "vwap": sg(np.nan_to_num(F("vw")), .001),
     "pdhl": F("pd").astype(int), "rpos": np.where(F("rp") > .8, 1, np.where(F("rp") < .2, -1, 0)), "orb": F("orb").astype(int),
     "gap": sg(np.nan_to_num(F("gap")), .004), "rsi2": np.where(F("rsi") < 10, 1, np.where(F("rsi") > 90, -1, 0)),
     "vsurge": np.where(np.nan_to_num(F("vs")) >= 2, np.sign(np.nan_to_num(F("r30"))), 0).astype(int), "lead": sg(np.nan_to_num(F("lead")), .003)}
FL = {k: np.array([r[3][k] for r in rows], bool) for k in rows[0][3]}
def evaluate(Sx):
    best = []; both = tot = 0
    for rn, sv in Sx.items():
        for mode, sgn in (("따라", 1), ("반대", -1)):
            d0 = sv * sgn
            for fn, fm in FL.items():
                d = np.where(fm, d0, 0)
                ma = (d != 0) & (P == 0); mb = (d != 0) & (P == 1)
                if ma.sum() < 200 or mb.sum() < 200: continue
                for ex in EX:
                    r = np.where(d > 0, RES[ex][1], RES[ex][-1])
                    a, b = r[ma].mean(), r[mb].mean(); tot += 1
                    if a > 0 and b > 0: both += 1
                    nn = (d != 0) & (P == 2)
                    best.append((min(a, b), a, b, int(ma.sum()), int(mb.sum()), rn, mode, fn, ex, (d != 0).sum() / len(ds), r[nn].mean() if nn.sum() else np.nan, int(nn.sum())))
    best.sort(key=lambda x: -x[0]); return best, both, tot
c0 = []
for ex in EX[::5]:
    d = rng.integers(0, 2, nrow) * 2 - 1; r = np.where(d > 0, RES[ex][1], RES[ex][-1]); c0.append((ex, r[P == 0].mean(), r[P == 1].mean()))
print("C0 동전 방향(앞/뒤 평균, 3배·비용 0.08%):", " ".join(f"TP{ex[0]*100:.2f}/SL{ex[1]*100:.2f}/{ex[2]}분 {a*100:+.2f}/{b*100:+.2f}" for ex, a, b in c0))
best, both, tot = evaluate(S)
nulls = []
for _ in range(5):
    Sn = {rn: np.where(sv != 0, rng.integers(0, 2, nrow) * 2 - 1, 0) for rn, sv in S.items()}
    bn, cn, tn = evaluate(Sn); nulls.append((bn[0][0] if bn else np.nan, cn, tn))
print(f"탐색 조합 {tot}개(앞·뒤 각 200회+) 중 앞·뒤 모두>0 {both}개 ({both/max(tot,1):.1%}) | 무작위 방향 5회 최고 min(앞,뒤) {[f'{x[0]*100:+.2f}%' for x in nulls]} 둘다>0 {[f'{x[1]/max(x[2],1):.1%}' for x in nulls]}")
print("실제 상위 12 (★판정 아님, 고른 뒤 값): 규칙·방향·필터 | 익절/손절/보유 | 앞(n) 뒤(n) | 하루 신호 | 새(n)")
for b in best[:12]:
    print(f"  {b[5]}·{b[6]}·{b[7]} | TP{b[8][0]*100:.2f}/SL{b[8][1]*100:.2f}/{b[8][2]}분 | 앞 {b[1]*100:+.2f}%({b[3]}) 뒤 {b[2]*100:+.2f}%({b[4]}) | 하루 {b[9]:.2f} | 새 {b[10]*100:+.2f}%({b[11]})")
print("규칙별(필터 없음, TP0.50/SL0.33/120분) 앞/뒤 평균 (n):")
ex = (0.005, 0.0033, 120)
for rn, sv in S.items():
    for mode, sgn in (("따라", 1), ("반대", -1)):
        d = sv * sgn; r = np.where(d > 0, RES[ex][1], RES[ex][-1]); ma = (d != 0) & (P == 0); mb = (d != 0) & (P == 1)
        if ma.sum() > 50 and mb.sum() > 50: print(f"   {rn}·{mode}: 앞 {r[ma].mean()*100:+.2f}% ({ma.sum()}) 뒤 {r[mb].mean()*100:+.2f}% ({mb.sum()})")
json.dump({"best": [[float(x) if isinstance(x, (int, float, np.floating)) else str(x) for x in b[:8]] for b in best[:30]], "both": both, "tot": tot}, open(ROOT / "research/s_out/x2_lab.json", "w"))
