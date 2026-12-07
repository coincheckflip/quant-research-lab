# -*- coding: utf-8 -*-
"""
own_lab_m2.py — 묶음 m002: M8 큰 날 반대 / M8b / M8c (숫자는 CLAUDE.md 2026-10-12 지시 그대로, 결과 보기 전 고정).
사후 착시 위험: 중 (m001 0단계 표를 보고 만듦).
M8 : 신호 봉 시작 10:00~14:25 ET(m 30~295). 직전 6봉(30분) 거래량합 ≥ 직전20일 같은 6봉 합 평균×2.0, 직전30분 수익률 |r|≥2.0% → 다음 봉 시가 r 의 반대. 하루 첫 신호. 손절 3%.
M8b: 거래량×2.5, |r|≥3.0%. M8c: M8 을 m 150~295(12:00~14:25 ET) 만.
청산 EC(익절5%·15:55) / EA(익절2%) / EB(+2% 절반, 나머지 최고종가−2% 추적). M8c 는 ND1(1%)·ND2(2%) 도 보고.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import own_lab as L0
import own_lab_m as M

A_END, B_END = M.A_END, M.B_END


def mk(volx, rmin, tmin):
    def f(x, pr, pc, vw):
        b = x["b"]
        for i in range(6, len(b["m"])):
            if b["m"][i] < tmin or b["m"][i] > M.MAXI:
                continue
            k = b["m"][i] // 5
            base = np.nansum(pr["v"][k - 6:k])
            r = b["c"][i] / b["o"][i - 5] - 1
            if base > 0 and abs(r) >= rmin and b["v"][i - 5:i + 1].sum() >= volx * base:
                return i, (-1 if r > 0 else 1), 0.03
        return None
    return f


SIGS = {"M8 큰날반대": mk(2.0, 0.02, 30), "M8b 더강하게": mk(2.5, 0.03, 30), "M8c 새벽만": mk(2.0, 0.02, 150)}


def streak(rets):
    best = cur = 0; bl = 0.0; curl = 0.0
    for r in rets:
        if r <= 0:
            cur += 1; curl += r
            if cur > best or (cur == best and curl < bl):
                best, bl = cur, curl
        else:
            cur = 0; curl = 0.0
    return best, bl


def main():
    days = L0.load()
    prs = M.prep(days)
    rows = []
    for idx, x in enumerate(days):
        if prs[idx] is None:
            continue
        pc = days[idx - 1]["c"][-1]
        vw = M.vwap_bars(x)
        for nm, fn in SIGS.items():
            sg = fn(x, prs[idx], pc, vw)
            if not sg:
                continue
            i, s, sd = sg
            for ex in ["EC", "EA", "EB"] + (["ND1", "ND2"] if nm.startswith("M8c") else []):
                t = M.trade(x, i, s, sd, ex)
                if t:
                    t.update(sig=nm, ex=ex); rows.append(t)
    T = pd.DataFrame(rows); T["ret_pct"] = T.ret * 100
    T.to_csv(L0.ROOT / "research/dd/own_lab_m2_trades.csv", index=False, encoding="utf-8-sig")
    ds = [x["d"] for x in days[20:]]
    wA = sum(1 for d in ds if d <= A_END) / 5; wB = sum(1 for d in ds if A_END < d <= B_END) / 5
    def cell(g, wk=None):
        if not len(g): return "0"
        ls, ll = streak(g.sort_values("d").ret_pct.tolist())
        s = f"{len(g)}회 승률 {(g.ret>0).mean():.0%} 평균 {g.ret_pct.mean():+.2f}% 합 {g.ret_pct.sum():+.0f}% 연패 {ls}({ll*4:+.0f}%@4x)"
        return s + (f" 주{len(g)/wk:.2f}" if wk else "")
    out = ["| 규칙 | 청산 | 앞 | 뒤 | 새 | 전체 | 롱 평균(앞/뒤) | 숏 평균(앞/뒤) | 후보 | 목표선 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for (nm, ex), g in T.groupby(["sig", "ex"]):
        a, b, c = g[g.d <= A_END], g[(g.d > A_END) & (g.d <= B_END)], g[g.d > B_END]
        ok = len(a) >= 20 and len(b) >= 20 and a.ret_pct.mean() > 0 and b.ret_pct.mean() > 0
        goal = ok and a.ret_pct.mean() >= 1 and b.ret_pct.mean() >= 1
        sm = lambda s: " / ".join(f"{q.ret_pct.mean():+.2f}%({len(q)})" if len(q) else "-" for q in (a[a.side == s], b[b.side == s]))
        out.append(f"| {nm} | {ex} | {cell(a,wA)} | {cell(b,wB)} | {cell(c)} | {cell(g)} | {sm(1)} | {sm(-1)} | {'예' if ok else ''} | {'예' if goal else ''} |")
    out += ["", "## 사례 3개 날"]
    for d in [date(2026,10,2), date(2026,10,8), date(2026,10,9)]:
        g = T[(T.d == d) & (T.ex == "EC")]
        out.append(f"- {d}: " + ("신호 없음" if not len(g) else "; ".join(f"{r.sig} {'롱' if r.side>0 else '숏'} {r.ret_pct:+.2f}%" for r in g.itertuples())))
    out += ["", "## 최근 3개월(2026-06-23~09-22) EC 평균"]
    for nm, g in T[T.ex == "EC"].groupby("sig"):
        q = g[(g.d >= date(2026,6,23)) & (g.d <= B_END)]
        out.append(f"- {nm}: {len(q)}회 평균 {q.ret_pct.mean() if len(q) else 0:+.2f}%")
    txt = "\n".join(out)
    (L0.ROOT / "research/reports/own_lab_m2.md").write_text("# own_lab_m2 결과\n\n" + txt, encoding="utf-8")
    print(txt)

if __name__ == "__main__":
    main()
