# -*- coding: utf-8 -*-
"""
h122_cam_limit — 카마릴라 L3(롱)/H3(숏) 에 미리 건 지정가 반전, 50일선 방향만 (트랙 H 새 계열: 일봉 피벗 지정가의 정석)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-CAM-LIMIT   (1번째)
  규칙: 전일 고가·저가·종가로 카마릴라 L3·L4·H3·H4(lib_ta.camarilla). 전일 종가가 50일 평균 위인 날은 롱만 — L3 에 지정가 매수, 아래인 날은 숏만 — H3 에 지정가 매도.
        주문은 09:35(m=5)에 낸다. 단 첫 5분봉 종가가 L3×(1+0.3%) 위(숏은 H3×(1−0.3%) 아래)일 때만(이미 레벨 근처/너머면 건너뜀). 유효 14:00(m=270)까지.
        체결되면 손절 = L4(숏 H4), 체결가 대비 1.5%~3%(3% 넘으면 매매 없음, 1.5% 미만은 1.5% 로), 익절 = 전일 피벗 P=(H+L+C)/3 (주문가 대비 +1.0% 이상 유리한 쪽일 때만 주문 — 목표가 너무 가까우면 건너뜀), 15:55 강제 청산(장중 청산). 하루 1회.
  값의 출처: Camarilla 피벗(Nick Scott): L3/H3 에서 반전 지정가, L4/H4 이탈 손절, 피벗 목표 — 오래 쓰이는 지정가 기반 단타 규칙. SOXL 에 맞게 바꾼 것은 50일선 방향 필터(롱/숏 한쪽만)와 손절폭 1.5~3% 범위뿐.
  왜 통할 것 같은가: 전일 범위로 정해진 L3 는 일중 반전이 많은 레벨로 알려졌고 지정가라 비용이 낮다. 추세 방향 필터로 역추세 진입을 줄인다.
  왜 안 통할 것 같은가: E 트랙 e012(돌파)·e021(반전, 시장가)이 불통과. L3 까지 밀리는 날은 L4 를 깨는 날일 수 있고 손익비가 1:1 에 가깝다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-CAM-LIMIT"
FAR, M_PLACE, VALID = 0.003, 5, 265
SMIN, SMAX = 0.015, 0.03
MIN_TGT = 0.01


def day_trades(by, d):
    tr = C.trend50(d)
    pc = T.prev_ohlc(d)
    if tr == 0 or pc is None:
        return None
    cam = T.camarilla(pc["h"], pc["l"], pc["c"])
    P = (pc["h"] + pc["l"] + pc["c"]) / 3
    b1, b5, vw = C.ctx(by, d)
    c0 = b5[0]["c"]
    if tr > 0:
        lim, stop = cam["L3"], cam["L4"]
        if c0 <= lim * (1 + FAR):
            return None
    else:
        lim, stop = cam["H3"], cam["H4"]
        if c0 >= lim * (1 - FAR):
            return None
    if (P - lim) * tr / lim < MIN_TGT:
        return None
    cands = [dict(m_place=M_PLACE, side=tr, limit=lim, stop=stop, target=P)]
    return C.one_per_day(b1, d, cands, tag=FAMILY, valid=VALID, hold=600, smin=SMIN, smax=SMAX)


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
