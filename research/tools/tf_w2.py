# -*- coding: utf-8 -*-
"""tf_w2.py — 트랙 TF: W2 VAL 회복→VAH 를 판정 봉 크기 T 로(TF_T). w_lab.py 소스를 읽어 bars5 의 묶음 크기만 T 로 바꿔 실행(가치 구역은 전날 정규장 1분봉 그대로).
 W2 는 SOXX 실제 좌표에서 판정하고 결과 = SOXX×3 − 0.08% (SOXL 결과는 근사로 같은 값). JSON(w2_T{T}.json)에 매매와 반대방향(alt) 결과를 같이 저장.
"""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
T = int(os.environ.get("TF_T", "5"))
src = open(ROOT / "research/tools/w_lab.py", encoding="utf-8").read()
rep = [("g = x.m // 5", f"g = x.m // {T}"),
       ('json.dump({"w2": [(str(t[0]), t[1], t[2], t[3], t[4]) for t in w2]}, open(ROOT / "research/s_out/w2.json", "w"))',
        f'json.dump({{"w2": [(str(t[0]), t[1], t[2], t[3], t[4]) for t in w2], "alt": [a[1] for a in al]}}, open(ROOT / "research/s_out/w2_T{T}.json", "w"))')]
import os as _os
if _os.environ.get("TF_SWING") == "1":
    # 스윙판: 보유 최대 3세션(3번째 날 15:55 시가 청산), 밤 넘기면 목표·손절 1분봉 판정 계속(갭은 시가 체결). 펀딩 0.03%/박 = SOXX 단위 0.01%/박(×3 뒤 0.03%).
    rep += [("def w2_exec(d, s, i0, e, tgt, stop, b):", """def w2_exec(d, s, i0, e, tgt, stop, b):
    k0 = ds.index(d); t0 = int(b.m.iloc[i0]); nights = 0
    for dd in range(3):
        if k0 + dd >= len(ds): break
        x = D[ds[k0 + dd]]; xs = x[x.m >= t0] if dd == 0 else x
        last_day = (dd == 2) or (k0 + dd + 1 >= len(ds))
        o_, h_, l_, c_, m_ = (xs[k].to_numpy(float) for k in ("open", "high", "low", "close", "m"))
        for q in range(len(xs)):
            if m_[q] >= 385:
                if last_day: return s * (o_[q] / e - 1) - 0.0001 * nights, "EOD"
                break
            if (l_[q] <= stop) if s > 0 else (h_[q] >= stop):
                px = stop if (dd == 0 and q == 0) else (min(o_[q], stop) if s > 0 else max(o_[q], stop)); return s * (px / e - 1) - 0.0001 * nights, "STOP"
            if (h_[q] >= tgt) if s > 0 else (l_[q] <= tgt):
                px = tgt if (dd == 0 and q == 0) else (max(o_[q], tgt) if s > 0 else min(o_[q], tgt)); return s * (px / e - 1) - 0.0001 * nights, "HIT"
        nights += 1
    return s * (c_[-1] / e - 1) - 0.0001 * nights, "END"

def w2_exec_intraday(d, s, i0, e, tgt, stop, b):""")]
    rep[1] = (rep[1][0], rep[1][1].replace("w2_T", "w2_SW_T"))
for a, b in rep:
    assert a in src, a
    src = src.replace(a, b)
exec(compile(src, str(ROOT / "research/tools/w_lab.py"), "exec"), {"__name__": "__main__", "__file__": str(ROOT / "research/tools/w_lab.py")})
