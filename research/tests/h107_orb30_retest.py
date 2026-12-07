# -*- coding: utf-8 -*-
"""
h107_orb30_retest — 첫 30분 고저 돌파 뒤 되돌림(재시험)에 지정가 (트랙 H B계열)

[결과 보기 전에 고정한 값]
  계열(FAMILY): H-ORB30-RETEST   (1번째)
  규칙: 오프닝 레인지 = 09:30~10:00 의 고가 ORH · 저가 ORL (1분봉). 10:00 이후 5분봉 종가가 처음으로 ORH 위(롱)/ORL 아래(숏)로 마감하는 봉을 '돌파'로 본다(하루 첫 돌파 하나만).
        그 봉 마감 때 ORH(롱)/ORL(숏)에 지정가를 낸다(60분 유효). 손절 = 반대쪽 끝 ORL(ORH) — 체결가 대비 1%~3% (3% 넘으면 매매 없음, 1% 미만은 1% 로 넓힘).
        익절 = 체결가에서 min(2×손절폭, 2%) 만큼. 보유는 15:55 까지. 하루 1회.
  값의 출처: queue_h.md 사전 값(30분 · 60분 유효 · 최대 3% · 2R 또는 2%). 1% 최소 손절폭은 3배 ETF 에서 0.5% 짜리 레인지 손절이 노이즈라 사전에 정한 값.
  왜 통할 것 같은가: 돌파 레벨은 되돌릴 때 지지로 바뀐다(E 트랙 e005 PDHL 재시험의 같은 아이디어를 개장 레인지에). 지정가라 비용도 낮다.
  왜 안 통할 것 같은가: 돌파가 진짜면 되돌리지 않는다(놓침 = 이길 매매). 되돌리는 날은 가짜 돌파가 많다(역선택). e063 계열 ORB30 은 E 트랙에서 모두 불통과였다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import h_common as C  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "H-ORB30-RETEST"
OR_MIN = 30
VALID = 60
SMIN, SMAX, TP_CAP = 0.01, 0.03, 0.02


def day_trades(by, d):
    b1, b5, vw = C.ctx(by, d)
    xs = [b for b in T.bars(b1, d, 1) if b["m"] < OR_MIN]
    if len(xs) < 20:
        return None
    orh, orl = max(b["h"] for b in xs), min(b["l"] for b in xs)
    for b in b5:
        if b["m"] < OR_MIN:
            continue
        side = 1 if b["c"] > orh else (-1 if b["c"] < orl else 0)
        if not side:
            continue
        lim = orh if side > 0 else orl
        stop = orl if side > 0 else orh
        sd0 = max(side * (lim - stop) / lim, SMIN)
        if sd0 > SMAX:
            return None
        tgt = lim * (1 + side * min(2 * sd0, TP_CAP))
        cands = [dict(m_place=b["m"] + 5, side=side, limit=lim, stop=stop, target=tgt)]
        return C.one_per_day(b1, d, cands, tag=FAMILY, valid=VALID, hold=600, smin=SMIN, smax=SMAX)
    return None


if __name__ == "__main__":
    C.main(__file__, FAMILY, day_trades)
