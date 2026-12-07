# -*- coding: utf-8 -*-
"""n_chain_eval.py — chain.pkl + 방향 규칙 → reports/n_search_v4.md"""
import sys, pickle
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n_search as N, n_chain as C
import n_search_run as RUN

SC = sys.argv[1]; OUT = sys.argv[2]
ch = pickle.load(open(SC, "rb"))
days = N.L0.load()
F, vch, ev = RUN.prep_for_chain(days)
nd = len(days); dts = np.array([x["d"] for x in days])
isA = dts <= N.A_END; isB = (dts > N.A_END) & (dts <= N.B_END); isN = dts > N.B_END
warm = np.arange(nd) >= 20


def stats(sign, T, ci, mask):
    sel = (sign != 0) & warm & mask & np.isfinite(ch["SUM"][(T, ci, 1)])
    S = np.where(sign > 0, ch["SUM"][(T, ci, 1)], ch["SUM"][(T, ci, -1)])
    Cn = np.where(sign > 0, ch["CNT"][(T, ci, 1)], ch["CNT"][(T, ci, -1)])
    out = []
    for pm in (isA, isB, isN):
        q = sel & pm; n = Cn[q].sum()
        out.append((int(n), (S[q].sum() / n) if n else np.nan, int(q.sum())))
    return out


def run(seed=None):
    rng = np.random.default_rng(seed) if seed is not None else None
    res = []
    for T in C.TT:
        d = N.dir_rules(F[T], vch, T)
        if rng is not None:
            n = len(d) // 2; d = {}
            for r in range(n):
                z = (rng.integers(0, 2, nd) * 2 - 1).astype(float); d[f"RND{r}+"] = z; d[f"RND{r}-"] = -z
        for dn, sign in d.items():
            for ci, cfg in enumerate(C.CFG):
                for en, mk in (("all", np.ones(nd, bool)), ("noevent", ~ev)):
                    res.append(((T, dn, cfg, en), stats(sign, T, ci, mk)))
    return res


real = run(); rnds = [run(100 + s) for s in range(5)]


def summ(res):
    ok = [r for r in res if r[1][0][0] >= 30 and r[1][1][0] >= 30]
    both = [r for r in ok if r[1][0][1] > 0 and r[1][1][1] > 0]
    tgt = [r for r in ok if r[1][0][1] >= .01 and r[1][1][1] >= .01]
    best = max([min(r[1][0][1], r[1][1][1]) for r in both], default=np.nan)
    return len(res), len(ok), len(both), len(tgt), best


def tl(T): return f"{9+(T+30)//60}:{(T+30)%60:02d}"


L = ["# N-search v4 — '1%씩 반복 익절' 연속 진입 (하루 여러 번)\n", open(C.__file__).read().split('"""')[1].strip().replace("\n", "  \n"), ""]
n, ok, both, tgt, best = summ(real)
L.append(f"조합 {n:,} (시각 2 × 방향 56 × 설정 18 × 이벤트 2) · 앞·뒤 각 30매매+ {ok:,} · 둘 다 평균>0 **{both}** · 둘 다 ≥ +1.0% **{tgt}** · min(앞,뒤) 최고 {100*best:+.2f}%\n")
L.append("무작위 방향 5회 기준선:\n\n| 회차 | 둘 다>0 | 목표선 | min(앞,뒤) 최고 |\n|---|---|---|---|")
bests = []
for k, r in enumerate(rnds):
    n2, ok2, b2, t2, be2 = summ(r); bests.append(be2); L.append(f"| {k+1} | {b2} | {t2} | {100*be2:+.2f}% |")
L.append(f"\n실제 {both}개 vs 무작위 평균 {np.mean([summ(r)[2] for r in rnds]):.0f}개 · 최고 실제 {100*best:+.2f}% vs 무작위 95선 {100*np.percentile(bests,95):+.2f}%\n")
# 설정별 평균 (방향 무관 평균)
L.append("## 설정별 평균 (모든 방향 규칙 평균, 매매당 순수익 — 방향 없는 베이스라인)\n\n| 시각 | 익절 | 손절 | 손절 뒤 | 앞 매매당 | 뒤 매매당 | 앞 매매 수/규칙 | 하루 평균 매매 |\n|---|---|---|---|---|---|---|---|")
agg = {}
for (T, dn, cfg, en), st in real:
    if en != "all": continue
    a = agg.setdefault((T, cfg), [[], [], [], []])
    if st[0][0]: a[0].append(st[0][1]); a[2].append(st[0][0])
    if st[1][0]: a[1].append(st[1][1]); a[3].append(st[1][2])
for (T, cfg), a in sorted(agg.items()):
    L.append(f"| {tl(T)} | {cfg[0]*100:g}% | {cfg[1]*100:g}% | {cfg[2]} | {100*np.mean(a[0]):+.3f}% | {100*np.mean(a[1]):+.3f}% | {np.mean(a[2]):.0f} | - |")
L.append("\n## 참고: 앞·뒤 중 작은 쪽이 큰 조합 12개 (★판정 아님)\n\n| 시각 | 방향 | 설정 | 이벤트 | 앞(n·평균) | 뒤(n·평균) | 새 날짜(n·평균) |\n|---|---|---|---|---|---|---|")
okr = [r for r in real if r[1][0][0] >= 30 and r[1][1][0] >= 30 and r[1][0][1] > 0 and r[1][1][1] > 0]
for (T, dn, cfg, en), st in sorted(okr, key=lambda r: -min(r[1][0][1], r[1][1][1]))[:12]:
    L.append(f"| {tl(T)} | {dn} | {cfg[0]*100:g}/{cfg[1]*100:g}/{cfg[2]} | {en} | {st[0][0]}·{100*st[0][1]:+.2f}% | {st[1][0]}·{100*st[1][1]:+.2f}% | {st[2][0]}·{100*st[2][1] if st[2][0] else float('nan'):+.2f}% |")
Path(OUT).write_text("\n".join(L), encoding="utf-8"); print("\n".join(L[3:12]))
