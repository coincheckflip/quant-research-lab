# -*- coding: utf-8 -*-
"""
e017_swing_sr — 장중 스윙 고점·저점 두 번 이상 막힌 레벨 돌파 (지지·저항: 돌파 추종 / 레벨 = 그날 스윙 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-SWING-SR
  규칙: 그날 5분봉 스윙 고점(좌우 3봉, 오른쪽 3봉이 끝나야 확정). 같은 가격(서로 ±0.3% 안)에서 스윙 고점이 2개 이상 확정되면
        그 묶음의 최고가를 '저항'으로 본다. 확정 이후 5분봉 종가가 저항 위로 처음 마감하면 롱(스윙 저점·지지 아래 마감은 대칭 숏).
        손절 = 돌파 봉 저가(숏은 고가), 익절 2R, 보유 120분, 진입 = 다음 봉 시가. 신호 봉 시작 10:30~15:00(m 60~330), 하루 최대 2회.
        스윙·묶음은 신호 봉 이전에 확정된 것만 쓴다.
  값의 출처: '두 번 이상 테스트된 수평 저항/지지' 가 고전 차트 분석의 기본(Edwards & Magee, Murphy). 0.3% 는 대기열 값.
  왜 통할 것 같은가: 여러 번 막힌 가격 위의 매물 소화는 상승 추진력이 됨.
  왜 안 통할 것 같은가: 장중 레벨이 같은 날 만들어져 SOXL 의 1~2% 진폭 안에서 흔함 → 돌파가 가짜일 때가 많고 손절 봉 저가가 가까워 잦은 손절.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-SWING-SR"
TOL = 0.003
WIN_A, WIN_B = 60, 330
HOLD = 120
MAX_PER_DAY = 2


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    b5 = c["b5"]
    sw = T.swing_points(b5, 3, 3)   # (확정 위치, 'H'|'L', 가격, 스윙 봉 위치)
    out = []
    used = set()
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        highs = [p for (cf, k, p, _) in sw if k == "H" and cf < i]   # cf < i: 신호 봉 i 이전에 확정
        lows = [p for (cf, k, p, _) in sw if k == "L" and cf < i]
        side = 0
        key = None
        for p in sorted(highs, reverse=True):
            grp = [q for q in highs if abs(q / p - 1) <= TOL]
            if len(grp) >= 2:
                lvl = max(grp)
                if ("H", round(lvl, 4)) not in used and b["c"] > lvl:
                    side, key = 1, ("H", round(lvl, 4))
                break
        if not side:
            for p in sorted(lows):
                grp = [q for q in lows if abs(q / p - 1) <= TOL]
                if len(grp) >= 2:
                    lvl = min(grp)
                    if ("L", round(lvl, 4)) not in used and b["c"] < lvl:
                        side, key = -1, ("L", round(lvl, 4))
                    break
        if not side:
            continue
        used.add(key)
        stop = b["l"] if side > 0 else b["h"]
        E.enter(out, c, i, side, stop=stop, tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
