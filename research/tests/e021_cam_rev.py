# -*- coding: utf-8 -*-
"""
e021_cam_rev — 카마릴라 H3/L3 반전 (지지·저항: 첫 터치 거부 / 가짜 돌파 반대 / 레벨 = 카마릴라 H3·L3)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-CAM-REV
  규칙: 카마릴라 피벗(전일 고·저·종가) H1~H4, L1~L4. 5분봉 고가가 H3 위로 갔다가 그 봉 종가가 H3 아래이면 숏(L3 대칭: 저가가 L3 아래 → 종가 L3 위 → 롱).
        손절 = H4(숏) / L4(롱), 익절 = 전일 종가 방향 첫 레벨(숏 H1 / 롱 L1)과 2R 중 진입가에서 가까운 것, 보유 120분.
        신호 봉 시작 09:45~14:00(m 15~255), 진입 = 다음 봉 시가, 한 레벨(H3/L3)에 하루 1번씩, 하루 최대 2회.
  값의 출처: Camarilla 표준 사용법(H3/L3 = 반전 구간, H4/L4 = 돌파 구간). 목표·손절은 대기열 값.
  왜 통할 것 같은가: H3/L3 는 전일 범위로 정한 '과열 구간' — 하루 대부분 H3/L3 안에서 평균회귀.
  왜 안 통할 것 같은가: SOXL 전일 범위가 커서 H3 가 +1~2%, 추세일엔 H3 를 뚫고 계속 감. 목표 H1 이 가까워 이익이 작음(R 0.67 안팎).
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-CAM-REV"
WIN_A, WIN_B = 15, 255
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    cam = T.camarilla(c["pd"]["h"], c["pd"]["l"], c["pd"]["c"])
    done = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= 2:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        for key in ("H3", "L3"):
            if key in done:
                continue
            if key == "H3" and b["h"] > cam["H3"] and b["c"] < cam["H3"]:
                side, stop, tgt1 = -1, cam["H4"], cam["H1"]
            elif key == "L3" and b["l"] < cam["L3"] and b["c"] > cam["L3"]:
                side, stop, tgt1 = 1, cam["L4"], cam["L1"]
            else:
                continue
            done.add(key)
            e = E.next_open(c, i)
            if e is None:
                continue
            sd = side * (e - stop) / e
            if sd <= 0:
                continue
            t2 = e * (1 + side * 2 * max(sd, 0.005))
            tgt = tgt1 if side * (tgt1 - e) > 0 and abs(tgt1 - e) < abs(t2 - e) else t2
            E.enter(out, c, i, side, stop=stop, target=tgt, hold=HOLD, tag=FAMILY)
            break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
