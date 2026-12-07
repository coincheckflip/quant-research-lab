# -*- coding: utf-8 -*-
"""n_r14.py — m057 m054 BR(오전 범위 중앙선 붕괴) 점검 (결과 보기 전 숫자 고정, 2026-10-13).
BR 그대로(범위≥4%) 의 E1/E2: 중앙값·상하위 5% 뺀 평균·분기별 평균. 동전 방향(같은 날·같은 진입 시각, 방향만 무작위) 1000회 → 앞·뒤 평균의 95선.
새 이름 변형 2개: BR2 = 범위≥3% / BR3 = 범위≥5% (나머지 BR 과 같음). 청산 E1 E2.
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
import importlib.util
src = (Path(__file__).parent / "n_r13.py").read_text().split("days = R2.load_days()")[0]
ns = {"__file__": str(Path(__file__).parent / "n_r13.py")}; exec(compile(src, "n_r13h", "exec"), ns)
trade = ns["trade"]
days = R2.load_days()


def run(th, rand=None, ex="E1"):
    out = []
    for D in days:
        r = D["rth"]; am = r[r.t < 720]
        if len(am) < 150: continue
        hi, lo = float(am.high.max()), float(am.low.min())
        if (hi - lo) / float(am.open.iloc[0]) < th: continue
        mid = (hi + lo) / 2; st = 1 if float(am.close.iloc[-1]) > mid else -1
        for _, b in r[(r.t >= 720) & (r.t <= 864)].iterrows():
            if (st > 0 and float(b.close) < mid) or (st < 0 and float(b.close) > mid):
                s = -st if rand is None else rand.choice([-1, 1])
                q = trade(r, int(b.t) + 1, s, ex)
                if q is not None: out.append((D["d"], s, q))
                break
    return out


def pm(res, p): return np.array([r for d, s, r in res if R2.per(d) == p])
for th, nm in ((.04, "BR"), (.03, "BR2"), (.05, "BR3")):
    for ex in ("E1", "E2"):
        res = run(th, ex=ex)
        print(f"{nm} {ex}:", " | ".join(f"{p} {R2.fmt(pm(res, p))}" for p in ("앞", "뒤", "새")))
        if nm == "BR":
            for p in ("앞", "뒤"):
                a = np.sort(pm(res, p)); k = max(1, int(len(a) * .05))
                print(f"   {p} 중앙값 {np.median(a)*100:+.2f}% 상하위5%뺀 {a[k:-k].mean()*100:+.2f}% 최고 {a[-3:]*100} 최저 {a[:3]*100}")
            q = {}
            for d, s, r in res:
                if R2.per(d) != "새": q.setdefault((d.year, (d.month - 1) // 3 + 1), []).append(r)
            print("   분기:", " ".join(f"{k[0]}Q{k[1]}:{len(v)}회{np.mean(v)*100:+.2f}%" for k, v in sorted(q.items())))
rng = np.random.default_rng(1)
for ex in ("E1", "E2"):
    A, B = [], []
    for _ in range(1000):
        res = run(.04, rng, ex)
        A.append(pm(res, "앞").mean()); B.append(pm(res, "뒤").mean())
    print(f"동전 BR {ex}: 앞 95선 {np.percentile(A,95)*100:+.2f}% 평균 {np.mean(A)*100:+.2f}% | 뒤 95선 {np.percentile(B,95)*100:+.2f}% 평균 {np.mean(B)*100:+.2f}%")
