# -*- coding: utf-8 -*-
"""w_sw.py — W1 국면 필터를 SW 규칙에 필터로 (queue_m.md 'W1': '같은 판정을 SW 규칙에도'). 정책(결과 보기 전 고정): 신호일(완성된 일봉) SOXX 일봉이 '한 방향 하락'이면 롱 진입 쉼, '한 방향 상승'이면 숏 진입 쉼.
대상 = sw_run.py 결과의 주 청산 변형(S1 c·S3 2박·S5 종가>5일선·S5 3박·S6 2박·S2). 판정: 앞·뒤 모두 매매당 > 0 · 각 20회 이상이고 원래보다 개선."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import sw_lab as S
R = {k: [(pd.Timestamp(a), b, c, d, e, f, pd.Timestamp(g)) for a, b, c, d, e, f, g in v] for k, v in json.load(open("research/sw/sw_results.json")).items()}
up, dn, wup, wdn = S.S2_flags()
idx = {d: i for i, d in enumerate(S.dates)}
def fm(tr):
    if not tr: return "0회"
    r = np.array([t[2] for t in tr]); return f"{len(r)}회 {np.mean(r>0):.0%} {r.mean()*100:+.2f}%"
for nm in ["S1·X·c +10/-6", "S3·X·2박", "S5·X·종가>5일선", "S5·X·3박", "S6·X·2박", "S2·X·한방향 멈춤"]:
    tr = R[nm]; keep = []; rem = []
    for t in tr:
        k = idx[t[0]]; i = k - 1                     # 신호일 = 진입 전 거래일
        bad = (t[1] > 0 and dn[i]) or (t[1] < 0 and up[i])
        (rem if bad else keep).append(t)
    pa = lambda x, p: [t for t in x if S.per(t[0]) == p]
    print(f"{nm}: 원래 앞 {fm(pa(tr,'앞'))} 뒤 {fm(pa(tr,'뒤'))} | 정책 앞 {fm(pa(keep,'앞'))} 뒤 {fm(pa(keep,'뒤'))} 최근 {fm([t for t in keep if t[0]>=S.REC])} | 뺀 앞 {fm(pa(rem,'앞'))} 뒤 {fm(pa(rem,'뒤'))}")
