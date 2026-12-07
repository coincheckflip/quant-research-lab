# -*- coding: utf-8 -*-
"""
g008_on_inventory — 선물(ES·NQ) 오버나이트 인벤토리 규칙: 프리마켓이 한쪽으로 쏠린 채 전일 가치영역 밖에서 열리면, 첫 15분 VWAP 눌림만 그 방향으로, 11:00 까지

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ON-INVENTORY
  규칙: 프리마켓(04:00~09:29 ET) 마지막 가격 P, 프리마켓 VWAP(대표가×거래량, 04:00 부터), 전일 종가 C, 전일 정규장 거래량 프로파일의 VAH·VAL(T.volume_profile).
        롱 인벤토리 = P > 프리마켓 VWAP 이고 P > C. 숏 인벤토리 = P < 프리마켓 VWAP 이고 P < C.
        롱 인벤토리이면서 개장 시가 > 전일 VAH 이면 롱만, 숏 인벤토리이면서 시가 < 전일 VAL 이면 숏만 허용.
        신호 = 개장 후 첫 15분 안(5분봉 시작 m 5·10 — m 0 은 VWAP 가 자기 자신이라 제외)의 ②식 눌림: 롱은 봉 저가 ≤ 정규장 VWAP×1.003 이고 종가 > VWAP 이고 양봉(숏은 대칭), 다음 봉 시가 진입.
        손절 = 눌림 봉 저가(숏은 고가), 익절 없음, 11:00(정규장 m 90) 시간 청산(그 안에 15:55 규칙도 적용). 하루 1회.
  값의 출처: 선물 트레이더 '오버나이트 인벤토리'(Dalton, Mind Over Markets: 오버나이트 포지션이 한쪽이면 개장 후 그 방향 + 우위는 11시면 대부분 사라짐), ②의 VWAP 눌림 정의(0.3% 터치·양봉)와 '첫 15분'·'11:00' 은 대기열 값.
  왜 통할 것 같은가: 가치영역 밖에서 열고 오버나이트 쏠림이 같은 방향이면 개장 직후 되돌림이 지지받는다는 프로파일 이론.
  왜 안 통할 것 같은가: SOXL 프리마켓은 얇고 VAH 위 시가는 갭업이라 이미 연장된 상태 — 눌림이 곧 반전일 수 있다. 조건이 겹쳐 매매 수가 110 에 못 미칠 가능성이 크다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
  해석 메모: 대기열 문장 '첫 15분 안 VWAP 눌림 롱만, 11:00 까지만' 을 '신호는 첫 15분, 보유는 11:00 까지' 로 읽었다(잠그기 전 결정).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

M = H.M
FAMILY = "G-ON-INVENTORY"
TOUCH = 0.003
SIG_MS = (5, 10)
EXIT_M = 90


def pm_vwap(d):
    rows = T._load_ext().get(d, [])
    pv = vv = 0.0
    for t, o, h, l, c, v in rows:
        pv += (h + l + c) / 3 * v
        vv += v
    return pv / vv if vv > 0 else None


def day_trades(by_day, d):
    pm = T.premarket(d)
    pd_ = T.prev_ohlc(d)
    prev = T.prev_days(d, 1)
    if pm is None or pm["n"] < 30 or pd_ is None or not prev:
        return []
    pvw = pm_vwap(d)
    vp = T.volume_profile(by_day[prev[0]])
    if pvw is None or vp is None:
        return []
    b1 = by_day[d]
    op = b1[0][1]
    P, C = pm["last"], pd_["c"]
    if P > pvw and P > C and op > vp["vah"]:
        side = 1
    elif P < pvw and P < C and op < vp["val"]:
        side = -1
    else:
        return []
    b5 = T.bars(b1, d, 5)
    vw, _ = T.vwap_bands(b5)
    for i in range(len(b5) - 1):
        b = b5[i]
        if b["m"] not in SIG_MS or vw[i] is None:
            continue
        if side > 0:
            ok = b["l"] <= vw[i] * (1 + TOUCH) and b["c"] > vw[i] and b["c"] > b["o"]
            stop = b["l"]
        else:
            ok = b["h"] >= vw[i] * (1 - TOUCH) and b["c"] < vw[i] and b["c"] < b["o"]
            stop = b["h"]
        if not ok:
            continue
        m_in = b["m"] + 5
        t = T.trade(b1, d, m_in, side, stop=stop, hold=EXIT_M - m_in, tag=FAMILY)
        return [t] if t else []
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
