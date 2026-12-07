# -*- coding: utf-8 -*-
"""
research/eye/scan_cross.py — 다른 종목이 SOXL 보다 먼저 움직이나? (교차 종목 스캔, 2026-10-15)
  종목 p 마다 (a) 최근 30분 수익률 r6_p, (b) 시가 대비 move_p, (c) SOXL 대비 격차 gap6 = r6_p·β − r6_SOXL 를 5분위로 나눠
  SOXL 의 이후 60·120분 수익률(롱 기준, 비용 전)이 분위마다 어떤지 찾기 구간(2025-10-01~2026-06-30) vs 확인 구간(2026-07-01~09-22) 에서 본다.
  β 는 단순화: 지수 ETF(SOXX, QQQ)는 3, 개별주는 1 로 두지 않고 격차를 쓰지 않는다(상관만 본다).
"""
import json, math, statistics as st, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import eye_lib as E  # noqa: E402
import diag_signal as D  # noqa: E402
M = H.M
PEERS = ["SOXX", "QQQ", "NVDA", "AMD", "AVGO", "MU", "TSM", "TLT", "IEF", "UUP", "USO"]
SPLIT = "2026-06-30"


def tstat(x):
    return (st.mean(x) / (st.pstdev(x) / math.sqrt(len(x)))) if len(x) > 5 and st.pstdev(x) > 0 else 0.0


def main():
    by_day, days = H.data("full")
    days_all = H.all_days("SOXL")[1]
    peer_days = {}
    for p in PEERS:
        try:
            peer_days[p] = H.all_days(p)[0]
        except SystemExit:
            print("건너뜀", p)
    rows = []   # (구간, 종목별 특징 dict, r60, r120)
    for d in days:
        ctx = E.DayCtx(by_day, days_all, d)
        pb = {}
        for p, bd in peer_days.items():
            if d in bd:
                pb[p] = {b["m"]: b for b in M.rth_5m(bd[d], d)}
        for i in range(7, len(ctx.b5) - 1, 3):
            b = ctx.b5[i]
            if not (30 <= b["m"] <= 300):
                continue
            r = D.fwd(ctx, i, 1)
            if not r or 60 not in r or 120 not in r:
                continue
            f = {}
            rl = b["c"] / ctx.b5[i - 6]["c"] - 1
            for p, bars in pb.items():
                m0, m6 = b["m"], ctx.b5[i - 6]["m"]
                if m0 in bars and m6 in bars and 0 in bars or (m0 in bars and m6 in bars):
                    r6 = bars[m0]["c"] / bars[m6]["c"] - 1
                    f[f"{p}_r6"] = r6
                    f[f"{p}_gap6"] = r6 - rl if p in ("SOXX", "QQQ") else None
                    first = min(bars)
                    f[f"{p}_open"] = bars[m0]["c"] / bars[first]["o"] - 1
            rows.append(("A" if str(d) <= SPLIT else "B", f, r[60], r[120], b["m"]))
    A = [x for x in rows if x[0] == "A"]; B = [x for x in rows if x[0] == "B"]
    print(f"찾기 {len(A)} 확인 {len(B)}")
    out = []
    keys = sorted({k for x in rows for k, v in x[1].items() if v is not None})
    for k in keys:
        va = sorted(x[1][k] for x in A if x[1].get(k) is not None)
        if len(va) < 300:
            continue
        qs = [va[int(len(va) * p)] for p in (0.2, 0.4, 0.6, 0.8)]
        edges = [-1e18] + qs + [1e18]
        for q in range(5):
            lo, hi = edges[q], edges[q + 1]
            ia = [x for x in A if x[1].get(k) is not None and lo <= x[1][k] < hi]
            ib = [x for x in B if x[1].get(k) is not None and lo <= x[1][k] < hi]
            if len(ia) < 100 or len(ib) < 40:
                continue
            a120 = [x[3] for x in ia]; b120 = [x[3] for x in ib]
            out.append(dict(feat=k, q=q + 1, lo=lo, hi=hi, nA=len(ia), nB=len(ib), a60=st.mean([x[2] for x in ia]) * 100, a120=st.mean(a120) * 100,
                            ta=tstat(a120), b60=st.mean([x[2] for x in ib]) * 100, b120=st.mean(b120) * 100, tb=tstat(b120)))
    out.sort(key=lambda x: -abs(x["ta"]))
    json.dump(out, open(HERE / "scan_cross_out.json", "w"), ensure_ascii=False)
    for x in out[:25]:
        print(f"{x['feat']:<12} Q{x['q']} [{x['lo']:.4g},{x['hi']:.4g}) nA={x['nA']} 찾기 60 {x['a60']:+.3f}% 120 {x['a120']:+.3f}% t{x['ta']:+.1f} | 확인 nB={x['nB']} 60 {x['b60']:+.3f}% 120 {x['b120']:+.3f}% t{x['tb']:+.1f}")
    # 두 구간 같은 부호 + 둘 다 |t|>=1.5
    print("\n두 구간 부호 같고 둘 다 |t|≥1.5:")
    for x in sorted(out, key=lambda x: -min(abs(x['ta']), abs(x['tb']))):
        if x['ta'] * x['tb'] > 0 and min(abs(x['ta']), abs(x['tb'])) >= 1.5:
            print(f"{x['feat']:<12} Q{x['q']} [{x['lo']:.4g},{x['hi']:.4g}) 찾기 120 {x['a120']:+.3f}% t{x['ta']:+.1f} (n{x['nA']}) | 확인 120 {x['b120']:+.3f}% t{x['tb']:+.1f} (n{x['nB']})")


if __name__ == "__main__":
    main()
