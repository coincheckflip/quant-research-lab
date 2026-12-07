# -*- coding: utf-8 -*-
"""
research/eye/scan_features.py — 일반 탐색용 '부품 스캔' (2026-10-15)
  eye_lib.feats() 의 숫자 부품마다, 찾기 구간(2025-10-01~2026-06-30)에서 (날, 5분봉, 방향) 후보를 5분위로 나눠
  60분·120분 뒤 수익률(진입 방향, 비용 전)이 가장 좋은/나쁜 분위가 어디인지 본다. 같은 문턱을 확인 구간(2026-07-01~09-22)에서 다시 잰다.
  · 가설이 아니라 '어디를 파볼지' 고르는 도구. 여기서 나온 문턱으로 가설을 만들 때는 확인 구간 값을 같이 적고 y 번호로 새로 잠근다.
  · 후보 방향은 양방향 모두, 날마다 3봉에 1개 표본(중복 줄이기).
"""
import json
import math
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import eye_lib as E  # noqa: E402
import diag_signal as D  # noqa: E402

DISC = ("2025-10-01", "2026-06-30")
W0, W1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) >= 3 else (30, 300)      # 신호 봉 시작 시각 범위(개장 후 분)
SKIP = {"t_min", "piv_up_name", "piv_dn_name", "dbl_level", "pc_move", "gap", "open_move", "vwap_dist", "body", "vol_day"}


def collect(days, by_day, days_all, step=1):
    rows = []
    for d in days:
        ctx = E.DayCtx(by_day, days_all, d)
        for i in range(2, len(ctx.b5) - 1, step):
            b = ctx.b5[i]
            if not (W0 <= b["m"] <= W1):
                continue
            for side in (1, -1):
                r = D.fwd(ctx, i, side)
                if not r or 60 not in r or 120 not in r:
                    continue
                f = E.feats(ctx, i, side)
                rows.append((str(d), b["m"], side, f, r[60], r[120]))
    return rows


def tstat(x):
    return (st.mean(x) / (st.pstdev(x) / math.sqrt(len(x)))) if len(x) > 5 and st.pstdev(x) > 0 else 0.0


def tday(rows_, idx):
    """같은 날 후보는 서로 겹치므로 '날 단위 군집 표준오차' 로 보정한 t (풀링 평균 / 군집 SE). rows_ 원소 = (날, 분, 방향, feats, r60, r120)"""
    xs = [r[idx] for r in rows_]
    n = len(xs)
    if n < 6:
        return 0.0
    m = st.mean(xs)
    byd = {}
    for r in rows_:
        byd[r[0]] = byd.get(r[0], 0.0) + (r[idx] - m)
    se = math.sqrt(sum(v * v for v in byd.values())) / n
    return m / se if se > 0 else 0.0


def main():
    by_day, days = H.data("full")
    days_all = H.all_days("SOXL")[1]
    disc = [d for d in days if str(d) <= DISC[1]]
    hold = [d for d in days if str(d) > DISC[1]]
    A = collect(disc, by_day, days_all)
    B = collect(hold, by_day, days_all)
    print(f"찾기 후보 {len(A)} · 확인 후보 {len(B)}")
    names = sorted({k for r in A for k, v in r[3].items() if isinstance(v, (int, float)) and k not in SKIP and v == v})
    signed = lambda k: k.startswith(("s_", "prev_s_", "dbl")) or k in ("kal_flip",)
    out = []
    for k in names:
        # 방향 무관 부품(RSI·변동성·거래량 등)은 롱·숏이 서로 상쇄되므로 '롱 기준 수익률'(롱 후보만)로 본다 → 양수 = 롱에 유리, 음수 = 숏에 유리
        A_k = A if signed(k) else [r for r in A if r[2] == 1]
        B_k = B if signed(k) else [r for r in B if r[2] == 1]
        vals = sorted(r[3][k] for r in A_k if isinstance(r[3].get(k), (int, float)) and r[3][k] == r[3][k])
        if len(vals) < 200 or vals[0] == vals[-1]:
            continue
        qs = [vals[int(len(vals) * p)] for p in (0.2, 0.4, 0.6, 0.8)]
        edges = [-1e18] + qs + [1e18]
        for q in range(5):
            lo, hi = edges[q], edges[q + 1]
            ra = [r for r in A_k if isinstance(r[3].get(k), (int, float)) and r[3][k] == r[3][k] and lo <= r[3][k] < hi]
            rb = [r for r in B_k if isinstance(r[3].get(k), (int, float)) and r[3][k] == r[3][k] and lo <= r[3][k] < hi]
            ina = [r[4:] for r in A_k if isinstance(r[3].get(k), (int, float)) and r[3][k] == r[3][k] and lo <= r[3][k] < hi]
            inb = [r[4:] for r in B_k if isinstance(r[3].get(k), (int, float)) and r[3][k] == r[3][k] and lo <= r[3][k] < hi]
            if len(ina) < 80 or len(inb) < 30:
                continue
            a60, a120 = [x[0] for x in ina], [x[1] for x in ina]
            nDa, nDb = len({r[0] for r in ra}), len({r[0] for r in rb})
            b60, b120 = [x[0] for x in inb], [x[1] for x in inb]
            out.append(dict(feat=k + ("" if signed(k) else "(롱기준)"), q=q + 1, lo=lo, hi=hi, nA=len(ina), nB=len(inb),
                            a60=st.mean(a60) * 100, a120=st.mean(a120) * 100, ta120=tday(ra, 5), nDa=nDa,
                            b60=st.mean(b60) * 100, b120=st.mean(b120) * 100, tb120=tday(rb, 5), nDb=nDb))
    out.sort(key=lambda x: -abs(x["ta120"]))
    json.dump(out, open(HERE / ("scan_out.json" if (W0, W1) == (30, 300) else f"scan_out_{W0}_{W1}.json"), "w"), ensure_ascii=False)
    print("상위 30 (찾기 120분 날별 t 기준):")
    for x in out[:30]:
        print(f"{x['feat']:<18} Q{x['q']} [{x['lo']:.4g},{x['hi']:.4g}) nA={x['nA']} 찾기60 {x['a60']:+.3f}% 120 {x['a120']:+.3f}% t{x['ta120']:+.1f}(날{x['nDa']}) | 확인 nB={x['nB']} 60 {x['b60']:+.3f}% 120 {x['b120']:+.3f}% t{x['tb120']:+.1f}(날{x['nDb']})")


if __name__ == "__main__":
    main()
