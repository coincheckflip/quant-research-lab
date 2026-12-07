# -*- coding: utf-8 -*-
"""
e031_fib618 — 피보나치 61.8% 되돌림 반등 (지지·저항: 상승/하락 구간의 되돌림 레벨)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-FIB-RETRACE
  규칙: 그날 5분봉 스윙(좌우 3봉, 오른쪽 3봉 후 확정). 마지막으로 확정된 스윙 저점 L 뒤에 확정된 스윙 고점 H 가 있고 (H−L)/L ≥ 1.5% 이면 '상승 구간'.
        되돌림 레벨 = H − 0.618×(H−L). H 이후 고점이 H 를 넘지 않았고 L 도 깨지지 않은 상태에서, 5분봉 저가가 레벨×1.002 이하로 내려오고(저가 > L)
        종가가 레벨 위에서 양봉으로 마감하면 롱. 손절 = L ×0.999, 익절 = H(1.0 되돌림 = 구간 고점), 진입 = 다음 봉 시가.
        하락 구간(마지막 스윙 고점 뒤 스윙 저점, 낙폭 ≥ 1.5%)은 대칭: 레벨 = L + 0.618×(H−L), 고가가 레벨×0.998 이상 올라오고 종가가 레벨 아래서 음봉 마감 → 숏, 손절 = H ×1.001, 익절 = L.
        신호 봉 시작 10:30~15:00(m 60~330), 한 구간에 한 번, 하루 최대 2회, 보유 120분.
  값의 출처: 피보나치 되돌림 61.8% — 트레이더 사이에서 가장 흔한 되돌림 지지/저항. 구간 ≥1.5%·±0.2% 는 시험 전에 고정한 값(변동성 대비 노이즈 구간 제거용).
  왜 통할 것 같은가: 추세 안 되돌림이 황금비 근처에서 끝난다는 관행이 자기 충족적으로 작동.
  왜 안 통할 것 같은가: 피보나치는 레벨이 후행적으로 그려져 사후 착시 대표. 장중 SOXL 스윙은 1.5% 가 흔해 레벨이 너무 많음. 61.8% 에서 손절(스윙 저점)까지 거리가 목표와 같아(R≈1) 승률 55%+ 필요.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-FIB-RETRACE"
LEG_MIN = 0.015
TOL = 0.002
WIN_A, WIN_B = 60, 330
HOLD = 120
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    b5 = c["b5"]
    sw = T.swing_points(b5, 3, 3)   # (확정 위치, 종류, 가격, 스윙 봉 위치)
    out = []
    used = set()
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        conf = [s for s in sw if s[0] < i]
        lows = [s for s in conf if s[1] == "L"]
        highs = [s for s in conf if s[1] == "H"]
        if not lows or not highs:
            continue
        sl, sh = lows[-1], highs[-1]
        # 상승 구간: 저점 뒤 고점
        if sh[3] > sl[3]:
            L, H = sl[2], sh[2]
            key = ("up", sl[3], sh[3])
            if key not in used and (H - L) / L >= LEG_MIN:
                seg = b5[sh[3] + 1:i]
                if (not seg or max(x["h"] for x in seg) <= H) and min(x["l"] for x in b5[sl[3]:i]) >= L:
                    lvl = H - 0.618 * (H - L)
                    if b["l"] <= lvl * (1 + TOL) and b["l"] > L and b["c"] > lvl and b["c"] > b["o"]:
                        used.add(key)
                        e = E.next_open(c, i)
                        if e is not None and H > e:
                            E.enter(out, c, i, 1, stop=L * 0.999, target=H, hold=HOLD, tag=FAMILY)
                        continue
        # 하락 구간: 고점 뒤 저점
        if sl[3] > sh[3]:
            L, H = sl[2], sh[2]
            key = ("dn", sh[3], sl[3])
            if key not in used and (H - L) / L >= LEG_MIN:
                seg = b5[sl[3] + 1:i]
                if (not seg or min(x["l"] for x in seg) >= L) and max(x["h"] for x in b5[sh[3]:i]) <= H:
                    lvl = L + 0.618 * (H - L)
                    if b["h"] >= lvl * (1 - TOL) and b["h"] < H and b["c"] < lvl and b["c"] < b["o"]:
                        used.add(key)
                        e = E.next_open(c, i)
                        if e is not None and L < e:
                            E.enter(out, c, i, -1, stop=H * 1.001, target=L, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
