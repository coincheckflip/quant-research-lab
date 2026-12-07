# -*- coding: utf-8 -*-
"""
e025_intraday_mom — 장중 모멘텀: 첫 30분 수익률 방향으로 마감 30분 매매 (새 계열: 학술 '시간대 모멘텀')

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-INTRADAY-MOM
  규칙: r1 = (10:00 ET 직전 마지막 가격, 즉 첫 30분 마지막 분봉 종가) / 전일 종가 − 1  (전일 종가→10:00 수익률. 10:00 에 완성된 값).
        r1 > 0 이면 15:25 ET(m=355) 5분봉 시가에 롱, r1 < 0 이면 숏. 15:55 ET 강제 청산(= 30분 보유). 손절은 넓은 안전선 1.5%(고정).
        익절 없음. 하루 1회(모든 날). 롱·숏 모두.
  값의 출처: Gao, Han, Li, Zhou (2018, Journal of Financial Economics) 'Market intraday momentum' — 첫 30분 수익률이 마지막 30분 수익률을 양(+)의 방향으로 예측.
            진입·청산 시각(마감 30분)은 논문 그대로, 손절 1.5% 만 이 시험의 안전장치.
  왜 통할 것 같은가: 논문(SPY 등 ETF 에서 확인)이 기관 헤지·유동성 공급자의 마감 리밸런싱으로 설명. 레버리지 ETF 는 일일 리밸런싱이 마감에 몰려 더 강할 수 있음.
  왜 안 통할 것 같은가: 논문은 비레버리지 ETF 일평균 수익률 기준(비용 0.15% 는 크다). SOXL 개별 변동성에 묻힘. 30분 보유엔 비용 0.15% 가 부담.
  같은 계열 몇 번째: 1번째 (논문 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-INTRADAY-MOM"
M_IN = 355
HOLD = 30
STOP_SD = 0.015


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    if not c["pd"]:
        return out
    one = T.bars(c["b1"], d, 1)
    xs = [b for b in one if 0 <= b["m"] < 30]
    if not xs:
        return out
    r1 = xs[-1]["c"] / c["pd"]["c"] - 1
    if r1 == 0:
        return out
    side = 1 if r1 > 0 else -1
    t = T.trade(c["b1"], d, M_IN, side, sd=STOP_SD, hold=HOLD, tag=FAMILY)
    if t:
        out.append(t)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
