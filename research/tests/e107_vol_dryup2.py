# -*- coding: utf-8 -*-
"""
e107_vol_dryup2 — 눌림 구간 거래량 마름 뒤 재돌파, 마름 기준 0.6→0.8 (E-VOL-DRYUP 2번째)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-VOL-DRYUP
  규칙: 5분봉(3일 예열) 거래량 평균 A = 직전 20봉(검사 대상 3봉 앞까지). 직전 3봉 모두 거래량 < 0.8×A, 그 3봉이 VWAP 위(롱)에 있고(모든 종가 > VWAP),
        이번 봉 종가가 그 3봉 최고가 위 + 거래량 ≥ A → 롱. VWAP 아래(모든 종가 < VWAP)에서 3봉 최저가 아래 마감 + 거래량 ≥ A → 숏.
        다음 봉 시가 진입, 손절 = 그 3봉+이번 봉의 최저가(숏은 최고가) ∓0.1%, 익절 2R, 보유 120분, 신호 10:00~14:30, 하루 최대 2회.
  값의 출처: Minervini VCP·Wyckoff '공급 마름 후 상승' — 거래량이 마른 눌림 뒤 거래량이 붙은 재돌파가 추세 재개.
  왜 통할 것 같은가: 팔 사람이 사라진 뒤 매수 거래량이 터지는 지점은 추세 재개 신호.
  왜 안 통할 것 같은가: SOXL 5분 거래량 변동이 큼(3봉 연속 0.6배는 드물거나 노이즈). ② 와 같은 VWAP 위 눌림 틀의 변형이라 새 정보가 적을 수 있음.
  같은 계열 몇 번째: 2번째 — 바꾼 것 하나: 마름 기준 0.6×A → 0.8×A. 왜: e106(1번째) 평균 +0.11R(과거 +0.10R) 이나 21회뿐이라 통과 조건(75회)에 모자람 — 표본 확대 목적. 그 외 전부 동일. 사후 착시 위험: 높음(결과를 보고 완화).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-VOL-DRYUP"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    bs, i0 = T.bars_hist(by_day, sorted(by_day), d, 5, back=3)
    for j, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or j < 3:
            continue
        k = i0 + j
        if k < 24:
            continue
        A = sum(x["v"] for x in bs[k - 23:k - 3]) / 20
        dry = bs[k - 3:k]
        if A <= 0 or any(x["v"] >= 0.8 * A for x in dry) or b["v"] < A:
            continue
        vws = c["vw"][j - 3:j]
        if any(v is None for v in vws):
            continue
        if all(x["c"] > v for x, v in zip(dry, vws)) and b["c"] > max(x["h"] for x in dry):
            lo = min(min(x["l"] for x in dry), b["l"])
            E.enter(out, c, j, 1, stop=lo * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif all(x["c"] < v for x, v in zip(dry, vws)) and b["c"] < min(x["l"] for x in dry):
            hi = max(max(x["h"] for x in dry), b["h"])
            E.enter(out, c, j, -1, stop=hi * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
