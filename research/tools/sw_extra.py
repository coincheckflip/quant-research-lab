# -*- coding: utf-8 -*-
"""sw_extra.py — SW 보고 보조표: 급락 구간 3배 계좌, 갭 초과 손실 목록, S5 연도별·기준선·펀딩 민감도, '이틀 10%' 포획. sw_run.py 결과(research/sw/sw_results.json) 사용."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import sw_lab as S
R = {k: [(pd.Timestamp(a), b, c, d, e, f, pd.Timestamp(g)) for a, b, c, d, e, f, g in v] for k, v in json.load(open("research/sw/sw_results.json")).items()}
MAIN = ["S1·X·a 2박", "S1·X·b 5일선", "S1·X·c +10/-6", "S3·X·2박", "S4·X·1박", "S5·X·종가>5일선", "S6·X·2박", "S2·X·한방향 멈춤"]
WIN = {"2008-09~2009-03(합성)": ("2008-09-01", "2009-03-31"), "2020-03 급락": ("2020-02-15", "2020-04-30"), "2022 하락장": ("2022-01-01", "2022-12-31"), "2025-04 관세": ("2025-03-15", "2025-05-15")}
print("== 급락 구간 3배 계좌 (그 구간에 진입한 매매만 순서대로 복리; n · 계좌 누적 · 구간 최대낙폭 · 최악 1회)")
for nm in MAIN:
    cells = []
    for w, (a, b) in WIN.items():
        tr = [t for t in R[nm] if pd.Timestamp(a) <= t[0] <= pd.Timestamp(b)]
        if not tr: cells.append(f"{w}: 0회"); continue
        acc = np.where([t[4] for t in tr], -1.0, np.maximum(-1, 3 * np.array([t[2] for t in tr])))
        eq = np.cumprod(1 + acc); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
        cells.append(f"{w}: {len(tr)}회 {(eq[-1]-1)*100:+.0f}% 낙폭 {((eq/pk-1).min())*100:.0f}% 최악 {acc.min()*100:.0f}%")
    print(nm, "|", " | ".join(cells))
print("== 갭으로 손절보다 크게(2%p 초과) 잃은 매매 (진입일 방향 SOXL수익률 계좌3배)")
for nm in MAIN:
    ov = [t for t in R[nm] if t[5]]
    print(nm, f"{len(ov)}회:", "; ".join(f"{t[0].date()} {'롱' if t[1]>0 else '숏'} {t[2]*100:+.1f}%(계좌 {t[2]*300:+.0f}%)" for t in sorted(ov, key=lambda t: t[2])[:6]))
print("== 강제 정리(SOXL −33% 불리) 횟수·날짜:", {nm: [str(t[0].date()) for t in R[nm] if t[4]] for nm in MAIN})
# S5 연도별
tr = R["S5·X·종가>5일선"]
by = {}
for t in tr: by.setdefault(t[0].year, []).append(t[2])
print("== S5 연도별:", " ".join(f"{y}:{len(v)}회{np.mean(v)*100:+.1f}%" for y, v in sorted(by.items())))
# 펀딩 민감도 (S5 종가>5일선 · S2)
print("== 펀딩 민감도 (밤당 0.01/0.03/0.10%) 앞·뒤 평균:")
for nm in ("S5·X·종가>5일선", "S5·X·3박", "S2·X·한방향 멈춤"):
    cells = []
    for f in (0.0001, 0.0003, 0.001):
        a = [t[2] + (S.FUND - f) * t[3] for t in R[nm] if t[0] <= S.A_END]; b = [t[2] + (S.FUND - f) * t[3] for t in R[nm] if S.A_END < t[0] <= S.B_END]
        cells.append(f"펀딩{f*100:.2f}%: 앞 {np.mean(a)*100:+.2f}% 뒤 {np.mean(b)*100:+.2f}%")
    print(nm, "|", " | ".join(cells))
# 기준선: 무작위 진입일(롱) 같은 청산, 앞·뒤 같은 횟수 200회
rng = np.random.default_rng(3)
def base(nm, mode, stop, cap, n_a, n_b, runs=200):
    ia = [i for i in range(60, S.N - 15) if S.dates[i] <= S.A_END and S.dates[i] > S.FIRST + pd.Timedelta(days=5)]
    ib = [i for i in range(60, S.N - 15) if S.A_END < S.dates[i] <= S.B_END]
    out_a, out_b = [], []
    for _ in range(runs):
        ra = [S.sim(int(i), 1, stop, None, mode, False, cap)[0] for i in rng.choice(ia, n_a, replace=False)]
        rb = [S.sim(int(i), 1, stop, None, mode, False, cap)[0] for i in rng.choice(ib, n_b, replace=False)]
        out_a.append(np.mean(ra)); out_b.append(np.mean(rb))
    return np.percentile(out_a, 95), np.percentile(out_b, 95), np.mean(out_a), np.mean(out_b)
for nm, mode, stop, cap in (("S5·X·종가>5일선", ("ma5s5",), 0.08, 5), ("S5·X·3박", ("nights", 3), 0.08, 10)):
    sp = S.split(R[nm])
    a95, b95, am, bm = base(nm, mode, stop, cap, sp["앞"]["n"], sp["뒤"]["n"], 100)
    print(f"== 기준선 {nm}: 무작위 롱 진입(같은 청산·횟수) 앞 평균 {am*100:+.2f}% 95선 {a95*100:+.2f}% / 뒤 평균 {bm*100:+.2f}% 95선 {b95*100:+.2f}%  | 실제 앞 {sp['앞']['mean']*100:+.2f}% 뒤 {sp['뒤']['mean']*100:+.2f}%")
# 이틀 10%
c = S.LC; n2 = []
i = 0
while i < S.N - 2:
    if c[i + 2] / c[i] - 1 >= 0.10 and S.dates[i] > S.FIRST: n2.append(i); i += 3
    else: i += 1
yrs = (S.dates[-1] - S.FIRST).days / 365.25
print(f"== '이틀(종가→2일뒤 종가) SOXL ≥ +10%' 겹치지 않는 구간 {len(n2)}번 / {yrs:.1f}년 = 연 {len(n2)/yrs:.1f}번")
for nm in MAIN:
    ent = {t[0] for t in R[nm] if t[1] > 0}
    sg = sum(1 for i in n2 if S.dates[i + 1] in ent)
    print(f"   {nm}: 롱 진입 {len(ent)}번 중 그 구간 시작(진입 = 구간 다음날 시가)에 맞춘 것 {sg}/{len(n2)}")
