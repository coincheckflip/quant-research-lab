# -*- coding: utf-8 -*-
"""
e068_weekly_pivot — 주간 플로어 피벗(P·S1·R1) 첫 터치 반등 (지지·저항: 첫 터치 반등 / 레벨 = 지난주 H·L·C 피벗)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-WEEKLY-PIVOT
  규칙: 지난 주(직전 ISO 주) 정규장 고가·저가·종가로 플로어 피벗 P, R1, S1 (일간 E-PIVOT e009 와 같은 매매를 주간 레벨로).
        시가 > P 면 롱만: 5분봉 저가가 P 또는 S1 의 +0.2% 안까지 내려오고(저가 ≤ 레벨×1.002) 종가가 그 레벨 위 + 양봉 → 롱. 시가 < P 면 숏만: 고가가 P 또는 R1 의 −0.2% 안 + 종가가 레벨 아래 + 음봉 → 숏.
        그날 레벨마다 첫 터치만. 10:00~14:30(m 30~300), 다음 봉 시가 진입, 손절 = 봉 저가(고가) ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회.
  값의 출처: 플로어 피벗 표준식, 주간 피벗은 스윙 트레이더 관행. 0.2%·0.1% 는 e009 와 동일.
  왜 통할 것 같은가: 주간 레벨은 일간보다 더 많은 참여자가 봄.
  왜 안 통할 것 같은가: e009(일간 피벗) 표본이 적었고 과거 1년 −0.74R. SOXL 일간 변동이 커서 레벨이 쉽게 뚫림.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-WEEKLY-PIVOT"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.002
BUF = 0.001


def weekly_levels(d):
    dl, ds = T.daily()
    wk = d.isocalendar()[:2]
    prev = [x for x in ds if x < d and x.isocalendar()[:2] != wk]
    if not prev:
        return None
    pw = prev[-1].isocalendar()[:2]
    wd = [x for x in prev if x.isocalendar()[:2] == pw]
    h, l, cl = max(dl[x]["h"] for x in wd), min(dl[x]["l"] for x in wd), dl[wd[-1]]["c"]
    return T.floor_pivots(h, l, cl)


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    lv = weekly_levels(d)
    if not lv:
        return out
    o = c["open"]
    names = ["P", "S1"] if o > lv["P"] else ["P", "R1"]
    side = 1 if o > lv["P"] else -1
    used = set()
    for i, b in enumerate(c["b5"]):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        for nm in names:
            L = lv[nm]
            if nm in used:
                continue
            if side > 0 and b["l"] <= L * (1 + TOL) and b["l"] >= L * (1 - TOL * 3) and b["c"] > L and b["c"] > b["o"]:
                used.add(nm)
                E.enter(out, c, i, 1, stop=b["l"] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
            if side < 0 and b["h"] >= L * (1 - TOL) and b["h"] <= L * (1 + TOL * 3) and b["c"] < L and b["c"] < b["o"]:
                used.add(nm)
                E.enter(out, c, i, -1, stop=b["h"] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
                break
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
