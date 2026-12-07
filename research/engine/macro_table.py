# -*- coding: utf-8 -*-
"""
engine/macro_table.py — 장중 유가·금리·달러 lead-lag 표 (v21, 사용자 요청 2026-10-06)
USO(유가)·TLT(장기채, 금리와 반대)·UUP(달러)·IEF 의 직전 30분 변화가 컸을 때 SOXL 다음 30·60분 수익률.
시각 T = 5분 단위(10:00~15:00). 직전 30분 변화 = 종가(T-2분까지 완성된 봉) / 종가(T-32분) - 1 (2분 여유).
SOXL 앞날 수익률 = 종가(T) → 종가(T+30·60). 문턱 = 학습 구간(2024-12~2025-03) 변화 분포의 상·하위 20%(고정).
'같이 움직인다(상관)' 와 '먼저 움직인다(선행)' 는 다르다 — 표의 ① 은 같은 30분 동시 상관, ② 는 선행.
t 값은 같은 날 안 관측이 겹쳐 과대 → 참고(일 단위로 묶은 t 도 같이). 사용: python3 research/engine/macro_table.py
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import engine.data as ED   # noqa: E402
import engine.parts as P   # noqa: E402

SYMS = ("USO", "TLT", "UUP", "IEF")
TR_END = date(2025, 3, 31); OOS = date(2025, 4, 1)


def grid_close(D, sym, Ts):
    od = P._other_day(sym, D.d)
    if od is None:
        return None
    mm, o, c = od
    out = np.full(len(Ts), np.nan)
    for k, T in enumerate(Ts):
        j = int(np.searchsorted(mm, T - 2)) - 1   # mm <= T-3 … 보수적(2분 여유)
        if j >= 0 and mm[0] <= 5:
            out[k] = c[j]
    return out


def main():
    days = ED.build(verbose=False)
    Ts = np.arange(0, 391, 5)
    rows = []   # (date, sym, T, chg30, fwd30, fwd60, past30_soxl)
    for D in days:
        sc = np.full(len(Ts), np.nan)
        for k, T in enumerate(Ts):
            j = int(np.searchsorted(D.m, T)) - 1
            if j >= 0:
                sc[k] = D.c[j]
        g = {s: grid_close(D, s, Ts) for s in SYMS}
        for s in SYMS:
            if g[s] is None:
                continue
            for k in range(7, len(Ts) - 12):
                T = Ts[k]
                if T < 30 or T > 330:
                    continue
                a, b_ = g[s][k], g[s][k - 6]
                if np.isnan(a) or np.isnan(b_) or b_ <= 0 or np.isnan(sc[k]) or np.isnan(sc[k - 6]):
                    continue
                rows.append((D.d, s, int(T), a / b_ - 1, sc[k + 6] / sc[k] - 1, sc[k + 12] / sc[k] - 1, sc[k] / sc[k - 6] - 1))
    import collections
    by = collections.defaultdict(list)
    for r in rows:
        by[r[1]].append(r)
    def per(rs):
        return ("학습 24-12~25-03", [r for r in rs if r[0] <= TR_END]), ("앞 25-04~09", [r for r in rs if OOS <= r[0] < date(2025, 10, 1)]), ("뒤 25-10~", [r for r in rs if r[0] >= date(2025, 10, 1)])
    def stat(x):
        x = np.array(x) * 100
        if len(x) < 5:
            return "n<5"
        t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if x.std() > 0 else 0
        return f"{x.mean():+.3f}%(t{t:+.1f}, n{len(x)})"
    out = []
    out.append("## ① 같은 30분 동시 상관 (SOXL 직전 30분 수익률 vs 자산 직전 30분 변화, 구간별)")
    out.append("| 자산 | 학습 | 앞 | 뒤 |\n|---|---|---|---|")
    for s in SYMS:
        cells = []
        for nm, rs in per(by[s]):
            if len(rs) > 10:
                cells.append(f"{np.corrcoef([r[3] for r in rs], [r[6] for r in rs])[0,1]:+.2f}")
            else:
                cells.append("-")
        out.append(f"| {s} | " + " | ".join(cells) + " |")
    out.append("\n## ② 선행: 직전 30분 변화가 상위20%/하위20%(학습구간 분포 고정 문턱)일 때 SOXL 다음 30·60분 평균 수익률 (전체 평균 대비)")
    out.append("| 자산 | 문턱(하/상 %) | 구간 | 전체 평균 30분 | 상위20% 뒤 30분 | 하위20% 뒤 30분 | 상위20% 뒤 60분 | 하위20% 뒤 60분 |\n|---|---|---|---|---|---|---|---|")
    sumry = {}
    for s in SYMS:
        tr = [r[3] for r in by[s] if r[0] <= TR_END]
        lo, hi = np.quantile(tr, 0.2), np.quantile(tr, 0.8)
        for nm, rs in per(by[s]):
            if len(rs) < 20:
                continue
            up = [r for r in rs if r[3] >= hi]; dn = [r for r in rs if r[3] <= lo]
            out.append(f"| {s} | {lo*100:+.2f}/{hi*100:+.2f} | {nm} | {stat([r[4] for r in rs])} | {stat([r[4] for r in up])} | {stat([r[4] for r in dn])} | {stat([r[5] for r in up])} | {stat([r[5] for r in dn])} |")
            sumry[(s, nm)] = (np.mean([r[4] for r in up]) * 100 if up else 0, np.mean([r[4] for r in dn]) * 100 if dn else 0)
    out.append("\n## ③ 사용자 가설 문턱 그대로 (USO 직전 30분 > +0.4% → SOXL 숏이 맞나? / < −0.4% → 롱?) 다음 30분 SOXL 평균 수익률")
    out.append("| 구간 | USO>+0.4% 뒤 30분 | USO<−0.4% 뒤 30분 | USO 사이 | TLT<−0.3%(금리↑) 뒤 30분 | TLT>+0.3% 뒤 30분 | UUP>+0.15% 뒤 30분 | UUP<−0.15% 뒤 30분 |\n|---|---|---|---|---|---|---|---|")
    for nm, _ in per(by["USO"]):
        pass
    for k in range(3):
        nm = per(by["USO"])[k][0]
        u = per(by["USO"])[k][1]; t_ = per(by["TLT"])[k][1]; d_ = per(by["UUP"])[k][1]
        f = lambda rs, cond: stat([r[4] for r in rs if cond(r[3])])
        out.append(f"| {nm} | {f(u, lambda x: x > 0.004)} | {f(u, lambda x: x < -0.004)} | {f(u, lambda x: abs(x) <= 0.004)} | {f(t_, lambda x: x < -0.003)} | {f(t_, lambda x: x > 0.003)} | {f(d_, lambda x: x > 0.0015)} | {f(d_, lambda x: x < -0.0015)} |")
    txt = "\n".join(out)
    print(txt)
    (HERE.parent / "reports" / "macro_leadlag_v21.md").write_text("# 장중 유가·금리·달러 lead-lag 표 (v21)\n\n" + __doc__ + "\n" + txt + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
