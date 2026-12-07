# -*- coding: utf-8 -*-
"""fwd_score.py — 새 날짜(2026-09-23~) 전진 채점: ② 숏만(E2-S) · ② 일봉 박스 국면만(W1 상태표에서 가장 안정적이던 칸) · ② 전체(참고). 새 규칙 없음 — 같은 ② 매매 목록(e2a_{soxl,soxx}.json, 엔진 PB2 TP3_120)에서 조건만 적용.
일봉 국면 = SOXX 전 완성 일봉의 '한 방향' 상태(w_lab.py 정의). 앞·뒤는 참고(판정은 새 날짜 15거래일·각 20회 이상일 때)."""
import io, contextlib, sys, json
from datetime import date
import numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
with contextlib.redirect_stdout(io.StringIO()):
    import w_lab as W
NEW0 = date(2026, 9, 23)
def per(d): return "앞" if d <= date(2025, 9, 30) else ("뒤" if d <= date(2026, 9, 22) else "새")
def f(x):
    x = np.asarray(x, float); return f"{len(x)}회 {np.mean(x>0):.0%} {x.mean()*100:+.2f}%" if len(x) else "0회"
for m in ("soxl", "soxx"):
    pb = [(date.fromisoformat(x[0]), x[1], x[2]) for x in json.load(open(f"research/s_out/e2a_{m}.json"))["pb2"]]
    print(f"=== ② ({m}) 전체 {len(pb)}회, 마지막 매매일 {max(t[0] for t in pb)}")
    sets = {"② 전체": pb, "E2-S ② 숏만": [t for t in pb if t[1] < 0], "② 일봉 박스 국면만": [t for t in pb if W.prior(W.d_state, t[0]) == "박스"],
            "(참고) ② 롱만": [t for t in pb if t[1] > 0], "(참고) 일봉 박스 × 숏": [t for t in pb if W.prior(W.d_state, t[0]) == "박스" and t[1] < 0]}
    for nm, s in sets.items():
        print(f"  {nm}: 앞 {f([t[2] for t in s if per(t[0])=='앞'])} | 뒤 {f([t[2] for t in s if per(t[0])=='뒤'])} | 새 {f([t[2] for t in s if per(t[0])=='새'])}")
    print("  새 날짜 ② 매매:", [(str(t[0]), '롱' if t[1] > 0 else '숏', f"{t[2]*100:+.2f}%", W.prior(W.d_state, t[0])) for t in pb if t[0] >= NEW0])
