# -*- coding: utf-8 -*-
"""d_port.py — 트랙 D 할 일 5 '조합 포트폴리오': 통과 후보 D3 계열을 같은 계좌에 겹치지 않게 넣었을 때 연수익·낙폭·월별 손실 확률·2,200만→1억 예상 기간(몬테카를로). 새 규칙 아님(d_full·d_d3var 의 D3·D3c 그대로, 비용 0.2%·종가 체결).
조각(sleeve): A = SPY D3, B = QQQ D3, C = SOXX D3c(RSI2<5)를 SOXL 현물 1배로 근사(SOXX×3 합성, 일간 수익률). 각 조각은 자기 신호 구간에만 투자(나머지는 현금 0%), 계좌 배분 = 균등(1/3씩) 및 C 만 · A+B 만 비교.
기간: 2002-01~2026-09-22(SOXX 2001-07 시작 + 200일 예열). 월별 수익은 일별 계좌 수익 월합성. 1억 도달 기간: 월 수익 블록 부트스트랩(12개월 블록) 5,000회, 시작 2,200만."""
import io, contextlib, sys, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
with contextlib.redirect_stdout(io.StringIO()):
    import d_full as F
def sleeve(name, k, th, ex=5):
    df = F.load(name); c = df.Close; dr = F.lev_daily(df, k).fillna(0); idx = df.index
    sma200 = c.rolling(200).mean(); smax = c.rolling(ex).mean()
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=.5, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    pos = pd.Series(0.0, index=idx); cost = pd.Series(0.0, index=idx); t = 201; n = 0
    while t < len(idx) - 1:
        if rsi.iloc[t] < th and c.iloc[t] > sma200.iloc[t]:
            j = t + 1
            while j < len(idx) - 1 and not (c.iloc[j] > smax.iloc[j]): j += 1
            pos.iloc[t + 1:j + 1] = 1.0; cost.iloc[j] = F.COST; t = j + 1; n += 1
        else: t += 1
    return (pos * dr - cost), pos, n
A, pa, na = sleeve("SPY", 1, 10); B, pb, nb = sleeve("QQQ", 1, 10); C, pc, nc = sleeve("SOXX", 3, 5)
common = A.index.intersection(B.index).intersection(C.index); common = common[common >= "2002-01-01"]
S = {"A SPY D3": A.loc[common], "B QQQ D3": B.loc[common], "C SOXX×3 D3c": C.loc[common]}
port = {"균등 1/3 (A+B+C)": (S["A SPY D3"] + S["B QQQ D3"] + S["C SOXX×3 D3c"]) / 3, "A+B 1/2": (S["A SPY D3"] + S["B QQQ D3"]) / 2, "C 단독": S["C SOXX×3 D3c"], "균등 ×2 레버": 2 * (S["A SPY D3"] + S["B QQQ D3"] + S["C SOXX×3 D3c"]) / 3}
exp = pd.DataFrame({"A": pa.loc[common], "B": pb.loc[common], "C": pc.loc[common]})
print(f"조각별 매매 수: A {na} B {nb} C {nc} | 기간 {common[0].date()}~{common[-1].date()} ({len(common)/252:.1f}년) | 시장 노출 A {exp.A.mean():.0%} B {exp.B.mean():.0%} C {exp.C.mean():.0%} | 셋 중 겹치는 날 {((exp.sum(axis=1)>=2).mean()):.0%}, 셋 다 {((exp.sum(axis=1)>=3).mean()):.1%}")
rng = np.random.default_rng(13)
def stats(r, nm):
    eq = (1 + r.clip(lower=-0.99)).cumprod(); yrs = len(r) / 252; mdd = (eq / eq.cummax() - 1).min()
    mo = (1 + r).groupby(r.index.to_period("M")).prod() - 1; neg = (mo < 0).mean()
    yr = (1 + r).groupby(r.index.year).prod() - 1
    # 1억 도달 (2,200만 시작): 월 수익 12개월 블록 부트스트랩
    mv = mo.values; need = np.log(10000 / 2200); months = []
    for _ in range(5000):
        lg = 0.0; m = 0
        while lg < need and m < 600:
            s = rng.integers(0, len(mv) - 12); blk = np.log1p(mv[s:s + 12]).sum(); lg += blk; m += 12
        # 정밀화: 블록 안에서 도달한 월 찾기
        if m >= 600 and lg < need: months.append(np.inf); continue
        lg -= blk; mm = m - 12
        for q in range(12):
            lg += np.log1p(mv[s + q]); mm += 1
            if lg >= need: break
        months.append(mm)
    months = np.array(months)
    print(f"{nm}: 연 {(eq.iloc[-1]**(1/yrs)-1)*100:+.1f}% · 낙폭 {mdd*100:.0f}% · 월 손실 비율 {neg:.0%} · 최악 월 {mo.min()*100:+.1f}% · 음수 연도 {int((yr<0).sum())}/{len(yr)} (최악 {yr.min()*100:+.1f}%) | 2,200만→1억: 중앙값 {np.median(months)/12:.1f}년 · 하위 10% {np.percentile(months,90)/12:.1f}년 (도달 못함 {np.mean(~np.isfinite(months)):.0%})")
for nm, r in port.items(): stats(r, nm)
print("2026-09-22 기준 최근 12개월(조각별 연수익): " + " ".join(f"{k} {((1+v[-252:]).prod()-1)*100:+.1f}%" for k, v in S.items()))
