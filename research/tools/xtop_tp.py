# -*- coding: utf-8 -*-
"""xtop_tp.py — E2 추가(새 이름 'XT-TP'): 원래 ② 청산(TP3_120: 익절 3% · 진입 120분 뒤 시가 · 손절 · 15:55) **위에** X-TOP2(꼭대기 신호 a 봉 → 다음 분 시가 청산)를 추가한 것.
이유: batch_e2c 정정(xt-8) — X-TOP2 는 TP3_120 을 빼고 돌려 ORIG 와 직접 비교가 안 됐고, 사용자 청산 방식은 '기존 청산 + 꼭대기 신호 시 먼저 판다'에 가깝다.
정의(결과 보기 전 고정, 2026-10-14): ② 진입·손절 = 엔진 PB2 그대로. 청산 = 아래 중 먼저 오는 것: 손절 / 익절 +3% / 진입 120분 뒤 시가 / X-TOP2(a 완성 뒤 다음 분 시가; a 정의는 xtop.py 와 같음: 윗꼬리(숏은 아랫꼬리)≥45%·거래량≥직전6봉×1.3·진입 뒤 최고 고가(숏 최저)·a 종가 기준 미실현 ≥ +1.0%) / 15:55.
같은 분 처리 순서는 sim1 과 같음(EOD → 손절 → 익절 → 120분). 비용 0.08%. 이것 하나만 시험(변형 없음). ②만(E2-4·E2-6 은 해당 없음).
사용: own_lab_s.py soxx|soxl tools/xtop_tp.py <모드>
"""
import sys, json
from pathlib import Path
import numpy as np
tdir = Path(__file__).parent
src = open(tdir / "xtop.py", encoding="utf-8").read().split("# ── 진입 목록")[0]
g = {"__file__": str(tdir / "xtop.py"), "__name__": "xtp"}
sys.argv = ["x", sys.argv[1] if len(sys.argv) > 1 else "x"]
exec(compile(src, "xtop_head", "exec"), g)
days, pb, sim1, per, LAST_FULL, COST = g["days"], g["pb"], g["sim1"], g["per"], g["LAST_FULL"], g["COST"]
sim_exit = g["sim_exit"]


def sim_tp(D, j, s, e, stop):
    n = len(D.m); b5 = D.b5; t0 = int(D.m[j]); a_idx = None; pending = None
    first = [k for k in range(len(b5["m"])) if int(b5["m"][k]) >= t0][0]
    for q in range(j, n):
        if pending is not None and q == pending:
            return s * (D.o[q] / e - 1) - COST, q, "XTOP2"
        if D.m[q] >= 385: return s * (D.o[q] / e - 1) - COST, q, "EOD"
        lo, hi = D.l[q], D.h[q]
        if (lo <= stop) if s > 0 else (hi >= stop):
            px = stop if q == j else (min(D.o[q], stop) if s > 0 else max(D.o[q], stop))
            return s * (px / e - 1) - COST, q, "STOP"
        tgt = e * (1 + s * 0.03)
        if (hi >= tgt) if s > 0 else (lo <= tgt): return s * (tgt / e - 1) - COST, q, "TP"
        if D.m[q] >= D.m[j] + 120: return s * (D.o[q] / e - 1) - COST, q, "T120"
        if pending is None and a_idx is None and (D.m[q] + 1) % 5 == 0:
            i = D.m[q] // 5
            if int(b5["m"][i]) < t0 or i + 1 >= len(b5["m"]): continue
            hmax_prev = (b5["h"][first:i] if s > 0 else -b5["l"][first:i]); hmax_prev = hmax_prev.max() if len(hmax_prev) else -1e18
            rg = b5["h"][i] - b5["l"][i]
            if rg > 0:
                wick = (b5["h"][i] - max(b5["o"][i], b5["c"][i])) if s > 0 else (min(b5["o"][i], b5["c"][i]) - b5["l"][i])
                fav_hi = (b5["h"][i] if s > 0 else -b5["l"][i]); vavg = b5["v"][max(0, i - 6):i].mean()
                if wick >= 0.45 * rg and b5["v"][i] >= 1.3 * vavg and fav_hi >= hmax_prev and s * (b5["c"][i] / e - 1) >= 0.01:
                    pending = q + 1
    return s * (D.c[-1] / e - 1) - COST, n - 1, "END"


rows = []
for t in pb:
    if t["d"] > LAST_FULL: continue
    D, j, s, e, sd = t["D"], t["j"], t["s"], t["e"], t["sd"]
    stop = e * (1 - s * sd)
    r0, _, _ = sim1(D, j, s, stop, "TP3_120", e)
    r1, q1, why = sim_tp(D, j, s, e, stop)
    hr = (int(D.m[j]) + 570) // 60
    rows.append((str(t["d"]), s, r0, r1, why, hr))
print(f"② 매매 {len(rows)}회; ORIG 재현 평균 {np.mean([r[2] for r in rows])*100:+.3f}% (엔진 ORIG 와 일치 점검)")
def st(v): v = np.array(v, float); return f"{len(v)}회 승률 {np.mean(v>0):.0%} {v.mean()*100:+.2f}%" if len(v) else "0회"
for lab, f in (("전체", lambda r: True), ("롱", lambda r: r[1] > 0), ("숏", lambda r: r[1] < 0)):
    for p in ("앞", "뒤", "새"):
        x = [r for r in rows if f(r) and per(__import__("datetime").date.fromisoformat(r[0])) == p]
        fired = [r for r in x if r[4] == "XTOP2"]
        print(f"{lab} {p}: ORIG {st([r[2] for r in x])} | XT-TP {st([r[3] for r in x])} | 발동 {len(fired)}회 평균차 {np.mean([r[3]-r[2] for r in fired])*100 if fired else float('nan'):+.2f}% 개선 {np.mean([r[3]>r[2] for r in fired]) if fired else float('nan'):.0%}")
x = rows
bad = [r for r in x if r[4] != "XTOP2" and abs(r[3] - r[2]) > 1e-9]
print(f"미발동인데 ORIG 와 값이 다른 매매 {len(bad)}회 (0 이어야 함)")
fh = {}
for r in x:
    if r[4] == "XTOP2": fh.setdefault(r[5], []).append(r[3] - r[2])
print("발동 매매 진입 시각(ET 시)별 평균차:", " ".join(f"{h}h:{np.mean(v)*100:+.2f}%({len(v)})" for h, v in sorted(fh.items())))
json.dump(rows, open(Path(__file__).resolve().parents[2] / "research/s_out" / f"xtop_tp_{sys.argv[1]}.json", "w"))
