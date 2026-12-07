# -*- coding: utf-8 -*-
"""
g020_orb30_atr60 — g011 의 2번째: 무진전 청산 90분 → 60분

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ORB30-ATR   (2번째)
  바꾼 것 하나: 무진전 시간 청산 90분 → 60분(진입 후 60분 안에 1.0×R 에 도달하지 못하면 60분째 봉 종가에 청산; 절반 몫의 시간 청산도 60분). 나머지(필터·진입·손절·분할 익절·15:55)는 g011 과 같다.
  이유: 출처 규칙이 '60~90분 안 진전 없으면 청산' 이라 범위의 다른 끝을 시험(1번째는 90분, g011 은 70% 가 무진전 청산이라 시간 손절 길이가 결과를 좌우). 결과를 보고 고른 값이 아니라 출처가 말한 범위의 다른 끝.
  사후 착시 위험: 중간 (g011 결과를 본 뒤의 시험).
  규칙: 30분 범위 R = 개장 후 첫 30분(m 0~29) 고가 − 저가. R < 직전 14일 일봉 ATR(가격 단위)의 50% 인 날만.
        5분봉 종가가 30분 고가 위면 롱·저가 아래면 숏(먼저 나온 방향, 신호는 m 30~330), 다음 봉 시가 진입. 손절 = 30분 범위 반대 끝.
        포지션 절반은 진입가 ± 1.0×R 에서 익절, 나머지 절반은 ± 1.5×R 에서 익절. 진입 후 90분 안에 1.0×R 에 도달하지 못하면(어느 쪽이든 남은 몫 전부) 90분째 봉 종가에 청산. 15:55 강제 청산. 하루 1회.
        R 계산: 두 몫의 평균(각 몫이 같은 손절·sd 를 쓰고 각각 왕복 비용을 낸다). t_out = 늦은 쪽.
  값의 출처: 선물 트레이더 ORB 정석(Crabel 'Day Trading with Short Term Price Patterns and Opening Range Breakout' 의 범위 필터 + 1R/1.5R 분할 익절, 대기열 값 그대로).
  왜 통할 것 같은가: 좁게 시작한 날은 범위 확장 방향으로 이어진다(Crabel). 분할 익절·90분 시간 손절로 손익 분포를 정리.
  왜 안 통할 것 같은가: SOXL 30분 범위는 대개 ATR 의 절반 넘는다(조건 충족 날이 적을 수 있음). 손절 = 반대 끝이면 범위가 클수록 손절폭이 4% 를 넘어 건너뛰어지고, 비용 0.15% 가 작은 범위에선 크다.
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 2번째
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-ORB30-ATR"
ATR_MAX = 0.5
WIN_B = 330
NOPROG_MIN = 60


def orb_trade(by_day, d, rng, tag):
    """30분 범위 rng(dict h,l) 로 돌파 → 2단 익절 매매 (하루 1회). 완성된 5분봉 종가 신호, 다음 봉 시가 진입."""
    w = rng["h"] - rng["l"]
    if w <= 0:
        return None
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    for i in range(len(b5) - 1):
        b = b5[i]
        if b["m"] < 30 or b["m"] > WIN_B:
            continue
        side = 1 if b["c"] > rng["h"] else (-1 if b["c"] < rng["l"] else 0)
        if not side:
            continue
        m_in = b["m"] + 5
        e = b5[i + 1]["o"]
        stop = rng["l"] if side > 0 else rng["h"]
        t_in = T.t_utc(d, m_in)
        ta = T.trade(b1, d, m_in, side, stop=stop, target=e + side * 1.0 * w, hold=NOPROG_MIN, tag=tag)
        if ta is None:
            return None
        best = [0.0]

        def exit_fn(k, x, side=side, e=e, w=w, best=best):
            fav = side * ((x[2] if side > 0 else x[3]) - e)
            best[0] = max(best[0], fav)
            return k + 1 >= NOPROG_MIN and best[0] < 1.0 * w

        tb = T.trade(b1, d, m_in, side, stop=stop, target=e + side * 1.5 * w, hold=400, exit_fn=exit_fn, tag=tag)
        if tb is None:
            return None
        out = dict(ta)
        out["R"] = (ta["R"] + tb["R"]) / 2
        out["t_out"] = max(ta["t_out"], tb["t_out"])
        out["why"] = f"{ta['why']}/{tb['why']}"
        return out
    return None


def day_trades(by_day, d):
    atr = T.daily_atr(d, 14)
    rng = T.opening_range(by_day[d], d, 30)
    if atr is None or rng is None:
        return []
    if (rng["h"] - rng["l"]) >= ATR_MAX * atr:
        return []
    t = orb_trade(by_day, d, rng, FAMILY)
    return [t] if t else []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
