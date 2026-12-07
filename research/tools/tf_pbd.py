# -*- coding: utf-8 -*-
"""tf_pbd.py — 트랙 TF: PBD P1~P5 를 봉 크기 T 로(환경변수 TF_T=5|15|60|240, 기본 15). p_pbd.py 소스를 그대로 읽어 '15분' 세 곳만 T 로 바꿔 실행한다.
 바뀌는 것: 봉 묶음 크기(m//15→m//T, bm 시작 분), 최대 보유 봉 수 16 은 그대로 '봉 수'(HOLD*T 분, 단 15:55 강제 청산이 먼저), 결과 JSON 이름. 봉 수로 정의된 숫자(Push 4봉·ATR14·박스 6봉·p+40)는 그대로.
 T=240 은 하루 2봉이라 push(4봉)가 이틀에 걸침 → 진입 조건(같은 날 다음 봉, 시작 ≤15:00)에서 대부분 탈락. 기준선·출력은 p_pbd 와 같음. JSON 에 반대 방향 결과(alt)도 넣는다.
사용: own_lab_s.py soxx|soxl tools/tf_pbd.py 2.5 <태그>  (TF_T=60 환경변수)
"""
import os, sys, runpy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
T = int(os.environ.get("TF_T", "15"))
src = open(ROOT / "research/tools/p_pbd.py", encoding="utf-8").read()
rep = [("g = m // 15", f"g = m // {T}"), ("bm.append(int(k * 15))", f"bm.append(int(k * {T}))"),
       ("t_end = min(m0 + HOLD * 15, EOD)", f"t_end = min(m0 + HOLD * {T}, EOD)"),
       ('"K%.1f" % K)), "w"))', f'"K%.1f_T{T}" % K)), "w"))'),
       ("res_json[r + SUF] = [(str(t[0]), t[1], t[2]) for t in T]", "res_json[r + SUF] = [(str(t[0]), t[1], t[2], t[3], t[4], t[5]) for t in T]"),
       ('trades.append((days[di]["d"], s, ret, alt[0] if alt else None, ds / e0))', 'trades.append((days[di]["d"], s, ret, alt[0] if alt else None, ds / e0, int(m0)))')]
SWING = os.environ.get("TF_SWING") == "1"
if SWING:
    # 스윙판(1시간·4시간): 보유 최대 3거래일(진입일 포함 3세션, 3번째 날 15:55 시가 청산), 밤을 넘기면 손절·익절은 1분봉으로 계속 판정하되 갭으로 손절/목표를 건너뛴 시가는 시가 체결(SW 갭 가정 A).
    # 비용 왕복 0.08% + 펀딩 0.03%/박(SOXL 기준 = 합성 SOXX×3 에서도 같은 값). 결과 JSON 이름에 _SW.
    rep += [("def sim_path(di, m0, s, stp, tgt):", """def sim_path(di, m0, s, stp, tgt):
    x = days[di]; m = x["m"]
    j = int(np.searchsorted(m, m0))
    if j >= len(m) or m[j] != m0:
        return None
    e = x["o"][j]
    if s > 0 and not (stp < e < tgt): return None
    if s < 0 and not (tgt < e < stp): return None
    nights = 0
    for dd in range(3):
        if di + dd >= len(days): break
        xd = days[di + dd]; md = xd["m"]
        q0 = j if dd == 0 else 0
        last_day = (dd == 2) or (di + dd + 1 >= len(days))
        for q in range(q0, len(md)):
            if md[q] >= EOD:
                if last_day:
                    return s * (xd["o"][q] / e - 1) - COST - 0.0003 * nights, e, (di + dd, int(md[q]))
                break
            lo, hi = xd["l"][q], xd["h"][q]
            if (lo <= stp) if s > 0 else (hi >= stp):
                px = stp if (q == q0 and dd == 0) else (min(xd["o"][q], stp) if s > 0 else max(xd["o"][q], stp))
                return s * (px / e - 1) - COST - 0.0003 * nights, e, (di + dd, int(md[q]))
            if (hi >= tgt) if s > 0 else (lo <= tgt):
                px = tgt if (q == q0 and dd == 0) else (max(xd["o"][q], tgt) if s > 0 else min(xd["o"][q], tgt))
                return s * (px / e - 1) - COST - 0.0003 * nights, e, (di + dd, int(md[q]))
        nights += 1
    return s * (days[min(di + 2, len(days) - 1)]["c"][-1] / e - 1) - COST - 0.0003 * nights, e, (min(di + 2, len(days) - 1), EOD)


def sim_path_intraday(di, m0, s, stp, tgt):"""),
        ("busy = 1; busy_t = (di, mx_)", "busy = 1; busy_t = mx_ if isinstance(mx_, tuple) else (di, mx_)"),
        (f'"K%.1f_T{T}" % K)), "w"))', f'"K%.1f_T{T}_SW" % K)), "w"))')]
for a, b in rep:
    assert a in src, a
    src = src.replace(a, b)
# p_pbd 의 변수 T(거래 목록)와 이름 충돌 방지: for r in RULES 안에서 T = out[r] 를 쓰므로 상수 이름을 바꿈
exec(compile(src, str(ROOT / "research/tools/p_pbd.py"), "exec"), {"__name__": "__main__", "__file__": str(ROOT / "research/tools/p_pbd.py")})
