# -*- coding: utf-8 -*-
"""
e061_ib_fade — 좁은 IB 날의 IB 가장자리 거부 (지지·저항: 첫 터치 거부 / 레벨 = 첫 60분 고·저, 균형일)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-IB-FADE
  규칙: IB = 첫 60분(09:30~10:30) 고가 IBH·저가 IBL. IB 폭 (IBH−IBL)/시가 가 직전 10거래일 같은 값 평균의 0.8배 이하인 날만(균형일 후보).
        11:00~14:30(m 90~300) 5분봉 고가가 IBH 이상으로 올라갔다가 종가는 IBH 아래이고 음봉 → 숏. 저가가 IBL 이하로 내려갔다가 종가가 IBL 위이고 양봉 → 롱.
        다음 봉 시가 진입, 손절 = 신호 봉 극값 ∓0.1%, 익절 = IB 중간값 (이 값이 2R 보다 멀면 2R), 보유 120분, 하루 최대 2회.
  값의 출처: Dalton Market Profile '균형일 가장자리 페이드'. 0.8배는 시험 전 고정, 신호는 IB 완성 후(11:00~)라 시간 겹침 없음.
  왜 통할 것 같은가: 좁은 IB 는 범위 내 회전일 확률↑, 가장자리 거부는 가운데로 복귀.
  왜 안 통할 것 같은가: 좁은 IB 뒤 돌파가 크게 나오는 날(수축 → 확장)이 있어 손실이 큼.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-IB-FADE"
NARROW = 0.8
WIN_A, WIN_B = 90, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def ib(by_day, d):
    xs = [b for b in T.bars(by_day[d], d, 1) if 0 <= b["m"] < 60]
    if len(xs) < 55:
        return None
    H, L = max(b["h"] for b in xs), min(b["l"] for b in xs)
    return H, L, (H - L) / xs[0]["o"]


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    r = ib(by_day, d)
    p = T.prev_days(d, 10)
    if r is None or len(p) < 10:
        return out
    prs = [ib(by_day, x) for x in p]
    prs = [x[2] for x in prs if x]
    if len(prs) < 8 or r[2] > NARROW * sum(prs) / len(prs):
        return out
    H, L, _ = r
    mid = (H + L) / 2
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        if b["h"] >= H and b["c"] < H and b["c"] < b["o"]:
            side, stop = -1, b["h"] * (1 + BUF)
        elif b["l"] <= L and b["c"] > L and b["c"] > b["o"]:
            side, stop = 1, b["l"] * (1 - BUF)
        else:
            continue
        nxt = E.next_open(c, i)
        if nxt is None:
            continue
        sd = abs(nxt - stop) / nxt
        tgt = mid if side * (mid - nxt) > 0 and abs(mid - nxt) / nxt <= 2 * sd else None
        E.enter(out, c, i, side, stop=stop, target=tgt, tp_R=None if tgt else 2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
