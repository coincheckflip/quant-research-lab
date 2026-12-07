# -*- coding: utf-8 -*-
"""n_search_report.py — pkl → 마크다운. 사용: python3.13 n_search_report.py v1.pkl out.md 제목 [rand.pkl]"""
import sys, pickle
from pathlib import Path
from collections import defaultdict
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n_search as N


def wf_stats(ev, which):
    out, picks = N.wf_summary(ev)
    res = {}
    for key in ("top1", "top5"):
        A, B, seqs = [], [], []
        for mm, seg in out[key]:
            (A if mm < (2025, 10) else B).append(seg); seqs.append(seg)
        res[key] = (np.concatenate(A) if A else np.array([]), np.concatenate(B) if B else np.array([]))
    return res, picks


def tl(T):
    return T if isinstance(T, str) else f"{9+(T+30)//60}:{(T+30)%60:02d}"


def line(a):
    if len(a) == 0: return "0회"
    streak = cur = 0; worst = 0.0; run = 0.0
    for r in a:
        if r <= 0: cur += 1; run += r
        else: cur = 0; run = 0.0
        streak = max(streak, cur); worst = min(worst, run)
    return f"{len(a)}회 · 승률 {100*(a>0).mean():.0f}% · 매매당 {100*a.mean():+.2f}% · 최대연패 {streak} · 연패구간 {400*worst:+.0f}%(4배)"


def main():
    import os
    if os.environ.get('EXSET') == '3':
        N.CB = N.CB3
    if os.environ.get('EXSET') == '2':
        N.NC = len(N.CB2); N.CB = N.CB2
    ev = pickle.load(open(sys.argv[1], "rb")); outp = sys.argv[2]; title = sys.argv[3]
    rnd = pickle.load(open(sys.argv[4], "rb")) if len(sys.argv) > 4 else None
    rows = ev["rows"]; NC = N.NC
    ncomb = len(rows) * NC
    L = [f"# {title}\n", f"조합 수: 그룹(시각×방향×필터) {len(rows)}개 × 청산 {NC}개 = **{ncomb:,}개** 시험 (앞=~2025-09-30 · 뒤=2025-10-01~2026-09-22 · 새 날짜 2026-09-23~ 는 판정에 안 씀)\n"]
    nA = np.array([r[1]["A"][0] for r in rows]); nB = np.array([r[1]["B"][0] for r in rows])
    mA = np.array([r[1]["A"][1] for r in rows]); mB = np.array([r[1]["B"][1] for r in rows])
    ok = (nA >= 20) & (nB >= 20)
    both = ok & (mA > 0) & (mB > 0)
    tgt = ok & (mA >= 0.01) & (mB >= 0.01)
    L.append(f"- 앞·뒤 각 20회 이상 조합: {ok.sum():,} / 둘 다 평균 > 0: **{both.sum():,}** ({100*both.sum()/max(ok.sum(),1):.1f}%) / 둘 다 ≥ +1.0%: **{tgt.sum():,}**")
    L.append(f"- 앞 평균의 전체 평균(20회+): {100*np.nanmean(np.where(ok,mA,np.nan)):+.3f}% · 뒤: {100*np.nanmean(np.where(ok,mB,np.nan)):+.3f}%  (비용 0.08% 포함)\n")
    # 상위 (참고용: 둘 중 작은 값 기준) — 판정 아님
    mn = np.where(both, np.minimum(mA, mB), -9)
    flat = np.argsort(-mn.ravel())[:15]
    L.append("## 참고: 앞·뒤 중 작은 쪽이 큰 조합 15개 (★판정 아님 — 고른 뒤 보는 값, 우연 포함)\n")
    L.append("| 시각 | 방향 | 필터 | 익절/손절/본전/시간 | 앞(n·평균) | 뒤(n·평균) | 뒤 승률 |\n|---|---|---|---|---|---|---|")
    for f in flat:
        g, c = divmod(f, NC)
        if mn[g, c] <= -9: break
        (T, dn, fn), res = rows[g]
        tp, sl, be, ts = N.CB[c]
        hh = tl(T)
        L.append(f"| {hh} | {dn} | {fn} | {tp*100:g}/{sl*100:g}/{'BE' if be else '-'}/{('%d:%02d'%(9+(ts+30)//60,(ts+30)%60)) if ts else '15:55'} | {res['A'][0][c]}·{100*mA[g,c]:+.2f}% | {res['B'][0][c]}·{100*mB[g,c]:+.2f}% | {100*res['B'][2][c]:.0f}% |")
    # 부품별 성적표
    L.append("\n## 부품별 성적표 (그 부품을 쓴 조합 전체 — 20회+ 조합만)\n")
    for what, idx in (("방향 규칙", 1), ("필터", 2), ("진입 시각", 0)):
        agg = defaultdict(lambda: [0, 0.0, 0.0, 0, 0])
        for g, ((T, dn, fn), res) in enumerate(rows):
            k = [T, dn, fn][idx] if idx else T
            if idx == 2: k = fn.rsplit("_", 1)[0] + "_" if "_" in fn and fn != "none" else fn
            sel = ok[g]
            a = agg[k]; a[0] += int(sel.sum()); a[1] += float(np.nansum(np.where(sel, mA[g], 0))); a[2] += float(np.nansum(np.where(sel, mB[g], 0)))
            a[3] += int((both[g]).sum()); a[4] += int((tgt[g]).sum())
        L.append(f"**{what}**\n\n| 부품 | 조합수 | 앞 평균 | 뒤 평균 | 둘 다>0 비율 | 목표선 |\n|---|---|---|---|---|---|")
        for k, a in sorted(agg.items(), key=lambda kv: -(kv[1][1] + kv[1][2]) / max(kv[1][0], 1)):
            if a[0] == 0: continue
            kk = tl(k) if idx == 0 else k
            L.append(f"| {kk} | {a[0]:,} | {100*a[1]/a[0]:+.3f}% | {100*a[2]/a[0]:+.3f}% | {100*a[3]/a[0]:.1f}% | {a[4]} |")
        L.append("")
    # 워크포워드 대표
    res, picks = wf_stats(ev, "")
    L.append("## 워크포워드 대표 (★판정) — 매달 직전 6개월(매매 15회+, 신뢰하한 lcb=평균−1.645·sd/√n)로 규칙 선택\n")
    L.append("- 앞부분 = 2025-04~2025-09 (6개월), 뒤부분 = 2025-10~2026-09-22")
    for key, nm in (("top1", "상위 1개를 그 달에 사용"), ("top5", "상위 5개를 그 달에 사용(매매는 규칙별로 따로 셈)")):
        a, b = res[key]
        L.append(f"- **{nm}**\n  - 앞부분: {line(a)}\n  - 뒤부분: {line(b)}")
    ver = "통과 후보" if all(len(res['top1'][i]) >= 20 and res['top1'][i].mean() > 0 for i in (0, 1)) else "불통과"
    L.append(f"\n판정(상위1 기준, 각 20회+ · 평균>0): **{ver}**\n")
    L.append("대표에 뽑힌 규칙(월별 1위):\n\n| 월 | 시각 | 방향 | 필터 | 청산 | 직전6개월 lcb | 그 달 매매 |\n|---|---|---|---|---|---|---|")
    for mm in ev["mlist"]:
        if picks[mm]:
            lcb, (T, dn, fn, c), seg, n = picks[mm][0]
            tp, sl, be, ts = N.CB[c]
            L.append(f"| {mm[0]}-{mm[1]:02d} | {tl(T)} | {dn} | {fn} | {tp*100:g}/{sl*100:g}/{'BE' if be else '-'}/{ts or 'EOD'} | {100*lcb:+.2f}% | {n}회 {100*seg.mean() if len(seg) else 0:+.2f}% |")
    # 무작위 기준선
    if rnd:
        L.append("\n## 무작위 기준선 (방향을 동전 던지기로 바꾼 같은 탐색, 5회)\n")
        L.append("| 회차 | 그룹수 | 앞·뒤 둘 다>0 조합 | min(앞,뒤) 최고 | 목표선 | 대표(상위1) 앞부분 | 대표 뒤부분 |\n|---|---|---|---|---|---|---|")
        bests = []
        for i, e in enumerate(rnd):
            r2 = e["rows"]
            a1 = np.array([r[1]["A"][0] for r in r2]); b1 = np.array([r[1]["B"][0] for r in r2])
            ma = np.array([r[1]["A"][1] for r in r2]); mb = np.array([r[1]["B"][1] for r in r2])
            o2 = (a1 >= 20) & (b1 >= 20); bo = o2 & (ma > 0) & (mb > 0)
            best = np.nanmax(np.where(bo, np.minimum(ma, mb), -9)); bests.append(best)
            rr, _ = wf_stats(e, "")
            L.append(f"| {i+1} | {len(r2)} | {bo.sum()} | {100*best:+.2f}% | {(o2&(ma>=.01)&(mb>=.01)).sum()} | {line(rr['top1'][0])} | {line(rr['top1'][1])} |")
        L.append(f"\n우연 최고(min(앞,뒤)) 분포: {', '.join('%+.2f%%'%(100*b) for b in bests)} → 95% 선 ≈ {100*np.percentile(bests,95):+.2f}%")
        real_best = float(np.max(np.where(both, np.minimum(mA, mB), -9)))
        L.append(f"실제 탐색 최고 min(앞,뒤) = {100*real_best:+.2f}%  → {'우연 분포 위' if real_best > np.percentile(bests,95) else '우연 분포 안(구분 안 됨)'}")
    Path(outp).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L[:12]))


main()
