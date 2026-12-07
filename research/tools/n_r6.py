# -*- coding: utf-8 -*-
"""n_r6.py — m043 PM2(프리마켓 ≥3% 이동의 반대 베팅) 의심 점검. 2026-10-13. (m041 에서 앞·뒤·새 모두 + 이고 승률 60~75% → 미래정보·체결 착시부터 의심)
[결과 보기 전에 고정] 대상: PM2, T ∈ {06:00(360), 07:30(450)}, 청산 X1(2/2/09:25)·X2(3/3/15:55) — m041 과 같은 규칙.
 C1 체결 지연 k = 1·5분 (신호는 T 직전 종가, 진입은 T+k 시가)  C2 추가 슬리피지 편도 0.10%(비용 0.28% 왕복)  C3 신호 직전 30분 1분봉 ≥20개 있는 날만
 C4 |x| 구간 [3,5) [5,8) ≥8 %  C5 월별 양(+) 비율  C6 롱/숏 분해  C7 무작위 방향(동전) 2000회: 같은 날·같은 청산의 평균 분포 (95% 선)
 C8 신호 봉 시가와 직전 종가의 괴리 |open_T / close_{T−1} − 1| 중앙값·95%.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import n_r5 as R5
import n_r2 as R2

S = R5.load_full("SOXL")
X = {"X1": (.02, .02, lambda T: 565), "X2": (.03, .03, lambda T: 955)}


def trades(T=360, xn="X2", delay=0, extra=0.0, cont=False, bucket=None, rnd=None):
    tp, sl, te = X[xn]
    out = []
    for d, D in S.items():
        day, pc = D["day"], D["pc"]
        prev = day[day.t == T - 1]
        if prev.empty:
            continue
        if cont and ((day.t >= T - 30) & (day.t < T)).sum() < 20:
            continue
        x = float(prev.close.iloc[0]) / pc - 1
        if abs(x) < .03:
            continue
        if bucket and not (bucket[0] <= abs(x) < bucket[1]):
            continue
        s = -int(np.sign(x)) if rnd is None else int(rnd.choice([-1, 1]))
        r = R5.sim(day, T + delay, s, tp, sl, te(T))
        if r is not None:
            out.append((d, s, r - extra, x))
    return out


def show(lab, v):
    print(lab, " | ".join(f"{p} {R2.fmt([r for d, s, r, x in v if R2.per(d) == p])}" for p in ("앞", "뒤", "새")))


for T in (360, 450):
    for xn in ("X1", "X2"):
        print("=====", T, xn)
        show("base", trades(T, xn))
        for k in (1, 5):
            show(f"C1 delay{k}", trades(T, xn, delay=k))
        show("C2 slip0.2%왕복", trades(T, xn, extra=0.002))
        show("C3 연속", trades(T, xn, cont=True))
        for b in ((.03, .05), (.05, .08), (.08, 9)):
            show(f"C4 |x| {b}", trades(T, xn, bucket=b))
        v = trades(T, xn)
        df = pd.DataFrame(v, columns=["d", "s", "r", "x"]); df["ym"] = df.d.map(lambda d: f"{d.year}-{d.month:02d}")
        mm = df.groupby("ym").r.mean()
        print("C5 월 양 비율", round((mm > 0).mean(), 2), "월 수", len(mm), "음수월", list(mm[mm < 0].index))
        for sd, nm in ((1, "롱"), (-1, "숏")):
            show(f"C6 {nm}", [t for t in v if t[1] == sd])
        if xn == "X2" and T == 360:
            rng = np.random.default_rng(7)
            base = np.mean([t[2] for t in v])
            nul = [np.mean([t[2] for t in trades(T, xn, rnd=rng)]) for _ in range(300)]
            print("C7 동전 방향 평균 분포 p5/p50/p95 %", np.percentile(nul, [5, 50, 95]) * 100, "실제", base * 100)
ratios = []
for d, D in S.items():
    day = D["day"]
    for T in (360, 450):
        a, b = day[day.t == T - 1], day[day.t == T]
        if len(a) and len(b):
            ratios.append(abs(float(b.open.iloc[0]) / float(a.close.iloc[0]) - 1))
print("C8 |open_T/close_{T-1}-1| 중앙값 %.4f%% 95%% %.3f%%" % (np.median(ratios) * 100, np.percentile(ratios, 95) * 100))
