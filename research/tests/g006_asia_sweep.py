# -*- coding: utf-8 -*-
"""
g006_asia_sweep — 'Asian range → London sweep'(ICT·금 트레이더 공통)를 '프리마켓 범위 → 정규장 첫 30분 스윕'으로

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ASIA-SWEEP
  규칙: 프리마켓(04:00~09:29 ET) 고가 H·저가 L 을 기준 범위로. 개장 후 첫 30분(5분봉 시작 m 0~25) 안에 5분봉 고가가 H 를 0.2% 이상 넘었다가(스윕) 그 봉 또는 이후 봉의 종가가 H 아래(범위 안)로
        돌아오면 → 숏, 다음 봉 시가 진입. 저가 쪽은 대칭(L 아래 0.2% 이상 → 종가가 L 위 → 롱). 손절 = 스윕 극값(개장 후 그때까지 고가/저가) ±0.1%,
        익절 = 범위 반대쪽 끝(L / H) 과 2R 지점 중 먼 쪽. 15:55 강제 청산. 하루 1회(먼저 나온 신호).
  값의 출처: ICT 'Asian range liquidity sweep'(런던 오픈의 아시아 범위 스윕 후 반전), 금 단타 트레이더 공통. 0.2%·0.1%·2R 는 FX 의 ≈20핍·10핍 감각을 SOXL 에 가격 비율로 옮긴 값(결과 보기 전에 정함).
  왜 통할 것 같은가: 개장 직후 프리마켓 고저 밖 스탑이 쓸려가면(유동성 사냥) 반대 방향 되돌림이 생긴다는 스마트머니 가설.
  왜 안 통할 것 같은가: 프리마켓 거래량은 얇고 갭 있는 날은 처음부터 범위 밖이다. 갭업 후 첫 봉이 이미 H 위에서 시작해 바로 안으로 돌아오는 경우가 적고, 첫 30분 안 매매 수가 적을 수 있다.
  사후 착시 위험: 낮음 (e087 첫 터치 거부와 다른 '돌파 후 복귀').
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-ASIA-SWEEP"
SWEEP = 0.002
PAD = 0.001
LAST_SIGNAL_M = 25


def day_trades(by_day, d):
    pm = T.premarket(d)
    if pm is None or pm["n"] < 30:
        return []
    H_, L_ = pm["h"], pm["l"]
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    swept_up = swept_dn = False
    for i in range(len(b5) - 1):
        b = b5[i]
        if b["m"] > LAST_SIGNAL_M:
            break
        hi = max(x["h"] for x in b5[:i + 1])
        lo = min(x["l"] for x in b5[:i + 1])
        if hi > H_ * (1 + SWEEP):
            swept_up = True
        if lo < L_ * (1 - SWEEP):
            swept_dn = True
        side = 0
        if swept_up and b["c"] < H_ and not (swept_dn and b["c"] > L_):
            side = -1
        elif swept_dn and b["c"] > L_:
            side = 1
        if not side:
            continue
        e = b5[i + 1]["o"]
        stop = hi * (1 + PAD) if side < 0 else lo * (1 - PAD)
        sd = side * (e - stop) / e
        if sd <= 0:
            continue
        opp = L_ if side < 0 else H_
        tgt_2r = e * (1 + side * 2 * max(sd, 0.005))
        tgt = min(opp, tgt_2r) if side < 0 else max(opp, tgt_2r)
        t = T.trade(b1, d, b["m"] + 5, side, stop=stop, target=tgt, hold=400, tag=FAMILY)
        if t:
            return [t]
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
