# -*- coding: utf-8 -*-
"""x3_lab.py — 트랙 X ③: BTC·ETH·NDX 일봉 스윙 (D3 눌림 · S1b/S1s 20일 돌파 추종). 숫자는 결과 보기 전 고정(2026-10-14), 기존 D3(d_full.py)·S1(queue_m 'S1')의 숫자 그대로 — 새 규칙 없음.
데이터 research/data_ext/daily_long/{BTC_USD(2014-09~),ETH_USD(2017-11~),IDX_NDX(1985~)}.csv (일봉 시가·종가). 1배, 코인 365일(주말 포함).
 D3: RSI(2, 와일더 EWM α=1/2) < 10 이고 종가 > 200일 단순평균 → 그 종가 매수, 이후 처음 종가 > 5일 단순평균인 날 종가 청산(최대 제한 없음), 청산 뒤 다음 날부터 재탐색.
 S1b: 종가 > 직전 20일 최고 종가 → 다음 날 시가 롱, 진입 뒤 처음 종가 < 5일선인 날 종가 청산. S1s: 종가 < 직전 20일 최저 종가 → 다음 날 시가 숏, 처음 종가 > 5일선인 날 종가 청산.
 비용: 코인 왕복 0.08% + 펀딩 0.03%/일(보유 일수 곱, 롱·숏 모두 지불 가정) / NDX(지수 ETF·선물 근사) 왕복 0.2%(트랙 D 와 같음).
 기간: 코인 앞 ~2022-12-31 / 뒤 2023-01-01~2026-09-22 / 새 2026-09-23~(데이터 있으면). NDX ① ~2009 ② 2010~17 ③ 2018~2026-09-22.
 판정(결과 보기 전): 모든 기간 매매당 평균 > 0 · 각 20회+ · 각 기간에서 '같은 횟수·같은 보유 일수 분포를 무작위 진입일에 둔 기준선' 95선 위 → 후보. 기준선은 매매 1,000회 복원추출한 평균의 95%.
점검: 진입 요일별 평균(미래 정보 점검)과 코인 상관(일간 수익률 3년).
"""
import numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "research/data_ext/daily_long"
END = pd.Timestamp("2026-09-22")
rng = np.random.default_rng(1014)
CFG = {"BTC": ("BTC_USD", "coin"), "ETH": ("ETH_USD", "coin"), "NDX": ("IDX_NDX", "idx")}
PER = {"coin": [("앞~2022", pd.Timestamp("1900-01-01"), pd.Timestamp("2022-12-31")), ("뒤2023~", pd.Timestamp("2023-01-01"), END), ("새", END + pd.Timedelta(days=1), pd.Timestamp("2100-01-01"))],
       "idx": [("①~2009", pd.Timestamp("1900-01-01"), pd.Timestamp("2009-12-31")), ("②2010~17", pd.Timestamp("2010-01-01"), pd.Timestamp("2017-12-31")), ("③2018~", pd.Timestamp("2018-01-01"), END)]}

def load(n):
    df = pd.read_csv(D / f"{n}.csv", parse_dates=["Date"]).set_index("Date")[["Open", "Close"]].astype(float).dropna()
    return df

def rules(df, kind):
    c, o = df.Close, df.Open; idx = df.index; n = len(df)
    cost = 0.0008 if kind == "coin" else 0.002; fund = 0.0003 if kind == "coin" else 0.0
    sma5, sma200 = c.rolling(5).mean(), c.rolling(200).mean()
    dd = c.diff(); up = dd.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-dd.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean(); rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    hi20 = c.rolling(20).max().shift(1); lo20 = c.rolling(20).min().shift(1)
    out = {"D3": [], "S1b": [], "S1s": []}
    t = 201
    while t < n - 1:
        if rsi.iloc[t] < 10 and c.iloc[t] > sma200.iloc[t]:
            j = t + 1
            while j < n - 1 and not (c.iloc[j] > sma5.iloc[j]): j += 1
            out["D3"].append((idx[t], t, j, c.iloc[j] / c.iloc[t] - 1 - cost - fund * (j - t), 1)); t = j + 1
        else: t += 1
    for nm, sgn in (("S1b", 1), ("S1s", -1)):
        t = 201
        while t < n - 2:
            sig = (c.iloc[t] > hi20.iloc[t]) if sgn > 0 else (c.iloc[t] < lo20.iloc[t])
            if sig:
                e = o.iloc[t + 1]; j = t + 1
                while j < n - 1 and not ((c.iloc[j] < sma5.iloc[j]) if sgn > 0 else (c.iloc[j] > sma5.iloc[j])): j += 1
                out[nm].append((idx[t + 1], t + 1, j, sgn * (c.iloc[j] / e - 1) - cost - fund * (j - t), sgn)); t = j + 1
            else: t += 1
    return out, c

def judge(rows, kind, df):
    res = {}
    for lab, a, b in PER[kind]:
        x = [r for r in rows if a <= r[0] <= b]; n = len(x)
        if not n: res[lab] = dict(n=0); continue
        v = np.array([r[3] for r in x]); r = dict(n=n, win=float((v > 0).mean()), mean=float(v.mean()), worst=float(v.min()))
        if n >= 5:
            durs = np.array([r_[2] - r_[1] for r_ in x]); cands = [i for i in range(len(df) - 40) if a <= df.index[i] <= b]
            if len(cands) > 50:
                cost = 0.0008 if kind == "coin" else 0.002; fund = 0.0003 if kind == "coin" else 0.0
                c = df.Close.to_numpy(); sgn = x[0][4]
                sims = []
                for _ in range(1000):
                    st = rng.choice(cands, n); du = rng.choice(durs, n); en = np.minimum(st + du, len(c) - 1)
                    sims.append(np.mean(sgn * (c[en] / c[st] - 1) - cost - fund * du))
                r["p95"] = float(np.percentile(sims, 95)); r["above"] = bool(v.mean() > r["p95"])
        res[lab] = r
    pers = [p[0] for p in PER[kind]][: (2 if kind == "coin" else 3)]
    res["formal"] = all(res[p].get("n", 0) >= 20 and res[p].get("mean", -1) > 0 and res[p].get("above", False) for p in pers)
    return res

allr = {}; rets = {}
for nm, (fn, kind) in CFG.items():
    df = load(fn); out, c = rules(df, kind); rets[nm] = c.pct_change()
    print(f"=== {nm} ({df.index[0].date()}~{df.index[-1].date()}, {len(df)}일)")
    for rn, rows in out.items():
        res = judge(rows, kind, df); allr[(nm, rn)] = res
        print(f"  {rn}: " + " | ".join(f"{p} {v['n']}회" + (f" 승률 {v['win']:.0%} {v['mean']*100:+.2f}% (95선 {v.get('p95', float('nan'))*100:+.2f}% {'위' if v.get('above') else '아래'}, 최악 {v['worst']*100:+.1f}%)" if v['n'] else "") for p, v in res.items() if p != "formal") + f" → 형식통과 {res['formal']}")
        dow = {}
        for r in rows: dow.setdefault(r[0].weekday(), []).append(r[3])
        print("     요일별(진입): " + " ".join(f"{'월화수목금토일'[k]}:{np.mean(v)*100:+.2f}%({len(v)})" for k, v in sorted(dow.items())))
R = pd.DataFrame(rets).dropna(); R = R[R.index >= R.index.max() - pd.Timedelta(days=3 * 365)]
SOXX = load("SOXX").Close.pct_change().rename("SOXX"); R = R.join(SOXX, how="inner")
print("== 일간 수익률 상관 (최근 3년, 코인-주식은 거래일만):"); print(R.corr().round(2).to_string())
import json
json.dump({f"{k[0]}|{k[1]}": v for k, v in allr.items()}, open(ROOT / "research/s_out/x3_lab.json", "w"), default=float)
