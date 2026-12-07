# -*- coding: utf-8 -*-
"""
e010_macd — 5분 MACD 히스토그램 전환 + 15분 MACD 방향 + VWAP (보조지표: MACD 다중 시간대)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-MACD
  규칙: 5분봉 MACD(12,26,9) 히스토그램이 ≤0 → >0 으로 바뀐 봉이 끝났을 때, 그 시점까지 완성된 15분봉의 MACD > 시그널이고 종가 > VWAP 이면 롱.
        반대(히스토그램 ≥0 → <0, 15분 MACD < 시그널, 종가 < VWAP)는 숏. 지표는 직전 3거래일부터 이어 계산(예열).
        신호 봉 시작 10:00~15:00, 진입 = 다음 봉 시가. 손절 = 최근 5봉 극값, 익절 없음, 5분 히스토그램이 반대로 전환한 봉이 끝나면 그 시점 1분봉 종가 청산, 최대 120분. 하루 최대 2회.
  값의 출처: MACD(12,26,9) 표준, 15분 확인은 다중 시간대 관행
  왜 통할 것 같은가: 상위 시간대 방향과 맞는 모멘텀 전환만 취함. 청산이 지표라 추세가 이어지면 길게 먹음.
  왜 안 통할 것 같은가: 히스토그램 전환은 잦아 휩쏘가 많고, 익절이 없어 이익이 작고 손실이 큼(e003 와 같은 문제).
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-MACD"
WIN_A, WIN_B = 30, 330
HOLD = 120
ONE = timedelta(minutes=1)


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    cl = [b["c"] for b in bs]
    _, _, h5 = T.macd(cl)
    # 15분봉 (날짜·m//15 묶음). 묶음은 m%15==10 인 5분봉이 끝나면 완성
    groups, gi = [], {}
    for j, b in enumerate(bs):
        key = (b["d"], b["m"] // 15)
        if key not in gi:
            gi[key] = len(groups)
            groups.append(dict(c=b["c"]))
        groups[gi[key]]["c"] = b["c"]
    m15, s15, _ = T.macd([g["c"] for g in groups])
    def done_group(j):
        b = bs[j]
        k = gi[(b["d"], b["m"] // 15)]
        return k if b["m"] % 15 == 10 else k - 1
    n = len(c["b5"])
    flip = [0] * n
    for k in range(n):
        j = i0 + k
        if j == 0 or h5[j] is None or h5[j - 1] is None:
            continue
        if h5[j - 1] <= 0 < h5[j]:
            flip[k] = 1
        elif h5[j - 1] >= 0 > h5[j]:
            flip[k] = -1
    out = []
    for i, b in enumerate(c["b5"]):
        if len(out) >= 2:
            break
        if not (WIN_A <= b["m"] <= WIN_B) or not flip[i] or c["vw"][i] is None:
            continue
        side = flip[i]
        g = done_group(i0 + i)
        if g < 0 or m15[g] is None or s15[g] is None:
            continue
        if side * (m15[g] - s15[g]) <= 0 or side * (b["c"] - c["vw"][i]) <= 0:
            continue
        w = c["b5"][max(0, i - 4):i + 1]
        stop = min(x["l"] for x in w) if side > 0 else max(x["h"] for x in w)
        ends = {T.t_utc(d, c["b5"][k]["m"] + 5) for k in range(i + 1, n) if flip[k] == -side}
        E.enter(out, c, i, side, stop=stop, hold=HOLD, tag=FAMILY,
                exit_fn=lambda k, x, ends=ends: (x[0] + ONE) in ends)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
