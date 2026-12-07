# -*- coding: utf-8 -*-
"""
e057_leadlag_nvda — NVDA 이 그날 고점/저점을 먼저 깰 때 뒤처진 SOXL 따라잡기 (교차 종목 선행·후행; 레벨 = 리더의 당일 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-LEADLAG-NVDA
  규칙: 리더 = NVDA 5분봉. 봉 i 에서 리더 종가가 그날 이전 봉들의 최고가를 넘어서고(리더 신고점 돌파 마감), SOXL 종가는 그날 이전 봉 최고가보다
        0.5% 이상 아래(아직 못 따라감)이면 SOXL 롱. 반대로 리더 종가가 그날 이전 봉 최저가 아래로 마감하고 SOXL 종가가 이전 봉 최저가보다 0.5% 이상 위이면 숏.
        다음 봉 시가 진입, 신호 10:00~15:00(m 30~330), 손절 = SOXL 최근 5봉 극값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: '선도주가 먼저 움직인다'는 선행·후행(lead-lag) 관행. 0.5% 는 시험 전 고정. 리더 데이터는 2025-09-22 부터라 과거 1년(old) 참고는 0회가 됨.
  왜 통할 것 같은가: SOXL 은 반도체 3배 ETF — 시장 선도(QQQ)/반도체 대장(NVDA)의 돌파를 뒤따라갈 수 있음.
  왜 안 통할 것 같은가: 실제로는 SOXL 이 이미 같은 방향으로 움직여 뒤처지는 경우가 드묾. 뒤처짐이 약세 신호일 수도.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-LEADLAG-NVDA"
SYM = "NVDA"
LAG = 0.005
WIN_A, WIN_B = 30, 330
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    qby, _ = H.all_days(SYM)
    if d not in qby:
        return out
    q5 = {b["m"]: b for b in T.bars(qby[d], d, 5)}
    b5 = c["b5"]
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or i < 1:
            continue
        q = q5.get(b["m"])
        prev_m = [x["m"] for x in b5[:i]]
        if q is None or not all(m in q5 for m in prev_m):
            continue
        qh = max(q5[m]["h"] for m in prev_m)
        ql = min(q5[m]["l"] for m in prev_m)
        sh = max(x["h"] for x in b5[:i])
        sl = min(x["l"] for x in b5[:i])
        if q["c"] > qh and b["c"] < sh * (1 - LAG):
            side = 1
        elif q["c"] < ql and b["c"] > sl * (1 + LAG):
            side = -1
        else:
            continue
        w = b5[max(0, i - 4):i + 1]
        stop = min(x["l"] for x in w) * (1 - BUF) if side > 0 else max(x["h"] for x in w) * (1 + BUF)
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
