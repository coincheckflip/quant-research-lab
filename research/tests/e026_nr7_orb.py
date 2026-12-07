# -*- coding: utf-8 -*-
"""
e026_nr7_orb — 변동성 압축 다음날의 오프닝 레인지 돌파 (지지·저항: 돌파 추종 / 레벨 = 개장 15분 고·저, 조건 = 전일 NR7 또는 인사이드 데이)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-NR7-ORB
  규칙: e001(E-ORB15)과 완전히 같은 매매 — 09:45 이후 5분봉 종가가 첫 15분 고가 위면 롱 / 저가 아래면 숏, 손절 = 레인지 중간값, 익절 = 레인지 폭×1, 신호 09:45~11:30, 하루 1회, 보유 120분.
        단 '전일이 최근 7 거래일 중 고저폭이 가장 작았거나(NR7), 전일이 그 전날의 고저 안에 들어간 인사이드 데이'인 날만 매매.
  값의 출처: Toby Crabel 'Day Trading with Short Term Price Patterns' — NR7/인사이드 데이 다음날 변동성 확장 + ORB.
  왜 통할 것 같은가: 압축 다음날 돌파는 확장 → 추세일 확률 ↑, e001 의 가짜 돌파를 거름.
  왜 안 통할 것 같은가: 조건이 겹쳐 매매 수가 e001(204회)의 1/3 이하 → 75회 미만일 가능성이 큼. SOXL 은 압축일 다음에도 갭이 큼.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-NR7-ORB"
OR_MIN = 15
WIN_A, WIN_B = 15, 120
HOLD = 120


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    nr, inside = T.nr_day(d, 7)
    out = []
    if not (nr or inside):
        return out
    orr = T.opening_range(c["b1"], d, OR_MIN)
    if not orr:
        return out
    mid, width = (orr["h"] + orr["l"]) / 2, orr["h"] - orr["l"]
    for i, b in enumerate(c["b5"]):
        if out:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        side = 1 if b["c"] > orr["h"] else (-1 if b["c"] < orr["l"] else 0)
        if not side:
            continue
        e = E.next_open(c, i)
        if e is None:
            continue
        E.enter(out, c, i, side, stop=mid, target=e + side * width, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
