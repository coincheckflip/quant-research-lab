# -*- coding: utf-8 -*-
"""
e032_hod_break — 그날 고점(HOD)/저점(LOD) 돌파 추종 (지지·저항: 그날 극값 돌파)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-HOD-BREAK
  규칙: 11:00 ET 이후(신호 봉 시작 m 90~330) 5분봉 종가가 '그 봉 이전까지 그날 모든 5분봉의 최고 고가'를 넘고 VWAP 위면 롱.
        종가가 이전까지 그날 최저 저가 아래이고 VWAP 아래면 숏. 손절 = 돌파 봉 저가(숏은 고가), 익절 2R, 보유 120분, 진입 = 다음 봉 시가. 하루 최대 2회.
  값의 출처: 데이 모멘텀 트레이더(Ross Cameron 등)의 'break of high of day' + VWAP 확인 관행. 11:00 시작은 점심 이후 오전 극값이 형성된 뒤만 보려는 설계.
  왜 통할 것 같은가: 신고점은 매도 물량이 소화됐다는 뜻이고, 추세일 후반 지속.
  왜 안 통할 것 같은가: 11시 이후 신고점은 이미 추세가 진행된 뒤 추격이라 되돌림에 걸림. SOXL 변동에서 돌파 봉 저가 손절이 가까워 잦은 손절.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-HOD-BREAK"
WIN_A, WIN_B = 90, 330
HOLD = 120
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    b5, vw = c["b5"], c["vw"]
    out = []
    hod, lod = None, None
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if hod is not None and WIN_A <= b["m"] <= WIN_B and vw[i] is not None:
            if b["c"] > hod and b["c"] > vw[i]:
                E.enter(out, c, i, 1, stop=b["l"], tp_R=2.0, hold=HOLD, tag=FAMILY)
            elif b["c"] < lod and b["c"] < vw[i]:
                E.enter(out, c, i, -1, stop=b["h"], tp_R=2.0, hold=HOLD, tag=FAMILY)
        hod = b["h"] if hod is None else max(hod, b["h"])
        lod = b["l"] if lod is None else min(lod, b["l"])
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
