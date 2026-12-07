# -*- coding: utf-8 -*-
"""
e082_double_bottom — 이중 바닥/이중 천장 (지지·저항: 같은 레벨 두 번 지켜짐 → 반등 / 레벨 = 장중 스윙 저점·고점 쌍)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-DOUBLE-BOTTOM
  규칙: 5분봉 스윙 저점(좌우 3봉) 두 개가 그날 안에서 서로 6봉 이상 떨어져 있고 가격 차 ≤ 0.3%, 두 저점 사이 최고가가 저점보다 1.0% 이상 위(목선)일 때,
        두 번째 저점이 확정되는 봉(스윙 봉 + 3) 이 끝나면 → 롱. 이중 천장(스윙 고점 쌍, 사이 최저가가 1.0% 이상 아래) → 숏.
        신호 10:30~15:00(m 60~330), 다음 봉 시가 진입, 손절 = 두 저점(고점) 중 더 바깥 값 ∓0.1%, 익절 2R, 보유 120분, 하루 최대 2회. 같은 쌍 한 번만.
  값의 출처: 고전 차트 패턴 이중 바닥/천장(Edwards & Magee). 0.3%·1.0%·6봉은 결과 보기 전에 고정(교과서에 수치가 없어 e017 의 0.3% 동일 + 목선 조건만 추가).
  왜 통할 것 같은가: 같은 가격에서 두 번 지켜진 수평 지지는 실제 매수 대기 물량이 있다는 증거.
  왜 안 통할 것 같은가: e017(스윙 레벨 돌파) −0.28R, e031(피보 반등) −0.05R. 확정 3봉 지연 후 진입이라 이미 반등한 뒤일 수 있음.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-DOUBLE-BOTTOM"
WIN_A, WIN_B = 60, 330
HOLD = 120
MAX_PER_DAY = 2
TOL = 0.003
NECK = 0.01
MIN_GAP = 6
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    b5 = c["b5"]
    sw = T.swing_points(b5, 3, 3)
    out = []
    used = set()
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        for (cf, k, p, pos) in sw:
            if cf != i:
                continue
            prevs = [s for s in sw if s[1] == k and s[0] < i and pos - s[3] >= MIN_GAP and abs(s[2] / p - 1) <= TOL]
            if not prevs:
                continue
            q = prevs[-1]
            seg = b5[q[3]:pos + 1]
            if k == "L":
                if max(x["h"] for x in seg) < max(p, q[2]) * (1 + NECK):
                    continue
                key = ("L", q[3], pos)
                if key in used:
                    continue
                used.add(key)
                E.enter(out, c, i, 1, stop=min(p, q[2]) * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
            else:
                if min(x["l"] for x in seg) > min(p, q[2]) * (1 - NECK):
                    continue
                key = ("H", q[3], pos)
                if key in used:
                    continue
                used.add(key)
                E.enter(out, c, i, -1, stop=max(p, q[2]) * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
