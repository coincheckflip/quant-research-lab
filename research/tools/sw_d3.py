# -*- coding: utf-8 -*-
"""sw_d3.py — D3 형 눌림 매수(SOXX 종가>200일선 & RSI(2)<10 → 다음 날 시가 진입, 청산 = 종가>5일선, 최대 60일)에 손절 변형을 sw_lab 엔진으로(3배 계좌·강제정리·갭 포함).
손절 변형(결과 보기 전 이름·숫자 고정, 계열 3번): N = 손절 없음(0.99) · A = −8%(S5 와 같음) · B = −10% · C = −15%(SOXL 기준). 신호일 종가 → 진입 = 다음 날 시가(보수적; d_full 은 종가 진입)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import sw_lab as S
r2 = S.rsi2(); sig = [(i, 1) for i in range(205, S.N) if S.XC[i] > pd.Series(S.XC).rolling(200).mean().to_numpy()[i] and r2[i] < 10]
def fm(p): return f"{p['n']}회 {p['win']:.0%} {p['mean']*100:+.2f}%" if p.get("n") else "0회"
for nm, stop in (("N 손절 없음", 0.99), ("A −8%", .08), ("B −10%", .10), ("C −15%", .15)):
    tr = S.run(sig, stop, ("ma5s5",), cap=60)
    sp = S.split(tr); a = sp["전체"]
    print(f"D3형 {nm}: 앞 {fm(sp['앞'])} | 뒤 {fm(sp['뒤'])} | 최근 {fm(sp['최근'])} | 새 {fm(sp['새'])} | 전체 {fm(a)} 3배 낙폭 {a['dd']*100:.0f}% 강제정리 {a['liq']} 최악 1회(계좌) {a['maxloss']*100:.0f}% 갭초과 {a['over']} 최종 ×{a['eq']:.2f}")
    for lev in (1, 2):
        b = S.pstat(tr, lev); print(f"    {lev}배 계좌: 낙폭 {b['dd']*100:.0f}% 최종 ×{b['eq']:.2f}")
    liq = [str(t[0].date()) for t in tr if t[4]]
    if liq: print("    강제정리 날짜:", liq[:8])
