# -*- coding: utf-8 -*-
"""
research/eye/grid_search.py — 2부품 조합 격자 탐색 (일반 탐색 G, 2026-10-15)
  eye_lib 부품(방향 보정된 것) 중 12종 × 문턱(찾기 구간 33%/67% 분위) 의 모든 2부품 AND 조합이 이후 120분 수익률(진입 방향, 비용 전)에서
  찾기 구간(2025-10-01~2026-06-30)에 평균 ≥ +0.35% · 날 군집 t ≥ 3 · 날 수 ≥ 50 를 만족하는지, 그리고 확인 구간(2026-07-01~09-22)에서도 같은 방향 ≥ +0.2% 인지 본다.
  · 시간 창 3개(30~90, 90~150, 150~300분) 각각. 규칙 수가 많아 우연 통과가 생기므로 '확인 구간 통과' + '무작위 섞기 대조'로 걸러서 본다.
  python research/eye/grid_search.py
"""
import itertools, math, random, statistics as st, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import eye_lib as E  # noqa: E402
import diag_signal as D  # noqa: E402

FEATS = ["s_open_move", "s_ext_move", "s_vwap_dist", "s_vwap_run", "s_color_6", "body_avg6", "s_body", "s_rej_wick", "s_bad_wick", "s_break12", "box12", "vol6",
         "s_rsi", "s_pos", "s_ema_gap", "s_kal_slope", "s_aroon", "atr14"]
WIN = [(30, 90), (90, 150), (150, 300)]


def rows(days, by_day, days_all):
    out = []
    for d in days:
        ctx = E.DayCtx(by_day, days_all, d)
        for i in range(2, len(ctx.b5) - 1):
            b = ctx.b5[i]
            if not (30 <= b["m"] <= 300):
                continue
            for side in (1, -1):
                r = D.fwd(ctx, i, side)
                if not r or 120 not in r:
                    continue
                f = E.feats(ctx, i, side)
                f["s_rsi"] = f["rsi14"] if side > 0 else 100 - f["rsi14"]
                f["s_pos"] = f["pos_in_range"] if side > 0 else 1 - f["pos_in_range"]
                out.append((str(d), b["m"], [f.get(k, float("nan")) for k in FEATS], r[120]))
    return out


def cl_t(mask, resp, dayid):
    x = resp[mask]
    n = len(x)
    if n < 100:
        return 0.0, 0.0, 0
    m = x.mean()
    ids = dayid[mask]
    # 날 군집 SE
    order = np.argsort(ids, kind="stable")
    ids_s, e = ids[order], (x - m)[order]
    uniq, start = np.unique(ids_s, return_index=True)
    sums = np.add.reduceat(e, start)
    se = math.sqrt((sums ** 2).sum()) / n
    return m, (m / se if se > 0 else 0.0), len(uniq)


def main():
    by_day, days = H.data("full")
    days_all = H.all_days("SOXL")[1]
    A = rows([d for d in days if str(d) <= "2026-06-30"], by_day, days_all)
    B = rows([d for d in days if str(d) > "2026-06-30"], by_day, days_all)
    print(f"찾기 행 {len(A)} 확인 행 {len(B)}")
    def arr(R):
        X = np.array([r[2] for r in R], float)
        y = np.array([r[3] for r in R], float)
        m = np.array([r[1] for r in R])
        dd = {s: k for k, s in enumerate(sorted({r[0] for r in R}))}
        di = np.array([dd[r[0]] for r in R])
        return X, y, m, di
    XA, yA, mA, dA = arr(A)
    XB, yB, mB, dB = arr(B)
    found = []
    ntested = 0
    for (w0, w1) in WIN:
        wa = (mA >= w0) & (mA <= w1)
        wb = (mB >= w0) & (mB <= w1)
        thr = {}
        for j, k in enumerate(FEATS):
            col = XA[wa, j]
            col = col[~np.isnan(col)]
            if len(col) < 200:
                continue
            thr[j] = (np.percentile(col, 33), np.percentile(col, 67))
        conds = []
        for j, (lo, hi) in thr.items():
            conds.append((j, "<=", lo)); conds.append((j, ">=", hi))
        for (c1, c2) in itertools.combinations(conds, 2):
            if c1[0] == c2[0]:
                continue
            ntested += 1
            def mk(X, w):
                a = (X[:, c1[0]] <= c1[2]) if c1[1] == "<=" else (X[:, c1[0]] >= c1[2])
                b = (X[:, c2[0]] <= c2[2]) if c2[1] == "<=" else (X[:, c2[0]] >= c2[2])
                return a & b & w
            ma = mk(XA, wa)
            m_, t_, nd = cl_t(ma, yA, dA)
            if m_ >= 0.0035 and t_ >= 3.0 and nd >= 50:
                mb = mk(XB, wb)
                mb_, tb_, ndb = cl_t(mb, yB, dB)
                found.append((t_, w0, w1, FEATS[c1[0]], c1[1], c1[2], FEATS[c2[0]], c2[1], c2[2], m_, nd, mb_, tb_, ndb))
    found.sort(reverse=True)
    print(f"검사한 규칙 {ntested}개 → 찾기 통과 {len(found)}개")
    ok = [f for f in found if f[11] >= 0.002 and f[13] >= 15]
    print(f"그중 확인 구간도 평균 ≥ +0.2% 인 것 {len(ok)}개")
    for f in (ok[:20] if ok else found[:12]):
        print(f"창 {f[1]}~{f[2]} | {f[3]} {f[4]} {f[5]:.4g} & {f[6]} {f[7]} {f[8]:.4g} | 찾기 평균 {f[9] * 100:+.2f}% t{f[0]:.1f} 날{f[10]} | 확인 평균 {f[11] * 100:+.2f}% t{f[12]:.1f} 날{f[13]}")


if __name__ == "__main__":
    main()
