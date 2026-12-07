# -*- coding: utf-8 -*-
"""sw_d3c.py — D3c(SOXX RSI2<5 & 종가>200일선, 청산 종가>5일선, 최대 60일, 손절 없음)를 SOXL 에 매매(sw_lab 엔진: 다음 날 시가 진입·갭·비용 0.08%+펀딩 0.03%/박). 레버리지 1·2·3배 계좌. 숫자는 d_d3var.py 의 D3c 그대로(새 규칙 아님)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import sw_lab as S
r2 = S.rsi2(); ma = pd.Series(S.XC).rolling(200).mean().to_numpy()
sig = [(i, 1) for i in range(205, S.N) if S.XC[i] > ma[i] and r2[i] < 5]
tr = S.run(sig, 0.99, ("ma5s5",), cap=60); sp = S.split(tr); a = sp["전체"]
f = lambda p: f"{p['n']}회 {p['win']:.0%} {p['mean']*100:+.2f}%" if p.get("n") else "0회"
print(f"D3c SOXL 매매 (손절 없음): 앞 {f(sp['앞'])} | 뒤 {f(sp['뒤'])} | 최근 {f(sp['최근'])} | 새 {f(sp['새'])} | 전체 {f(a)} 최악 1회(SOXL) {min(t[2] for t in tr)*100:.1f}% 평균 보유 {np.mean([t[3] for t in tr]):.1f}박 연 {len(tr)/((S.dates[-1]-S.dates[0]).days/365.25):.1f}회")
for lev in (1, 2, 3):
    b = S.pstat(tr, lev); print(f"  {lev}배 계좌: 낙폭 {b['dd']*100:.0f}% 최종 ×{b['eq']:.2f} 강제정리 {b['liq']} 최악 1회(계좌) {b['maxloss']*100:.0f}%")
print("  최근 5매매:", [(str(t[0].date()), f"{t[2]*100:+.1f}%", str(t[6].date())) for t in tr[-5:]])
print("  가장 큰 손실 3:", [(str(t[0].date()), f"{t[2]*100:+.1f}%") for t in sorted(tr, key=lambda t: t[2])[:3]])
