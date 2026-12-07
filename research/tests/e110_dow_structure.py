# -*- coding: utf-8 -*-
"""
e110_dow_structure — 장중 다우 이론 구조(고점·저점 연속 상승) + 스윙 고점 돌파 (지지·저항: 스윙 돌파 / 레벨 = 장중 확정 스윙 고·저)

[결과 보기 전에 고정한 값]
  계열(FAMILY): E-DOW-STRUCT
  규칙: 5분봉 스윙(좌우 2봉, 오른쪽 2봉이 끝나야 확정). 확정된 마지막 두 스윙 저점이 높아지고(L2>L1) 마지막 두 스윙 고점도 높아지는(H2>H1) '상승 구조'에서
        종가가 마지막 스윙 고점 H2 를 위로 넘는 봉(종가 > VWAP) → 다음 봉 시가 롱. 손절 = 마지막 스윙 저점 L2 −0.1%(4% 넘으면 패스), 익절 2R, 보유 120분.
        하강 구조(L2<L1, H2<H1)에서 L2 아래 마감(종가 < VWAP)은 대칭 숏. 스윙 고·저 하나당 첫 돌파만, 신호 10:00~14:30, 하루 최대 2회.
  값의 출처: Dow 이론(고점·저점 상승 = 상승 추세)과 스윙 돌파 매매. e015 E-SWING-SR 은 '같은 가격에서 여러 번 막힌 레벨' 이었고 이건 '추세 구조 + 스윙 돌파'.
  왜 통할 것 같은가: 구조가 확인된 방향의 스윙 돌파 = 추세 재개 신호, 손절은 구조의 무효화 지점.
  왜 안 통할 것 같은가: 5분 스윙이 짧아 노이즈(SOXL), 돌파 후 되돌림(e099·e108)과 달리 늦게 추격. 추세 추종 계열 대부분 마이너스.
  같은 계열 몇 번째: 1번째 (교과서 그대로)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e_common as E  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "E-DOW-STRUCT"
WIN_A, WIN_B = 30, 300
HOLD = 120
MAX_PER_DAY = 2
BUF = 0.001


def day_trades(by_day, d):
    c = E.day_ctx(by_day, d)
    out = []
    b5 = c["b5"]
    sw = T.swing_points(b5, 2, 2)
    used = set()
    for i, b in enumerate(b5):
        if len(out) >= MAX_PER_DAY:
            break
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        conf = [s for s in sw if s[0] <= i - 1]
        Hs = [s for s in conf if s[1] == "H"]
        Ls = [s for s in conf if s[1] == "L"]
        vw = c["vw"][i]
        if len(Hs) < 2 or len(Ls) < 2 or vw is None:
            continue
        H1, H2, L1, L2 = Hs[-2], Hs[-1], Ls[-2], Ls[-1]
        if H2[2] > H1[2] and L2[2] > L1[2] and b["c"] > H2[2] and b["c"] > vw and H2[3] not in used:
            used.add(H2[3])
            E.enter(out, c, i, 1, stop=L2[2] * (1 - BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
        elif H2[2] < H1[2] and L2[2] < L1[2] and b["c"] < L2[2] and b["c"] < vw and L2[3] not in used:
            used.add(L2[3])
            E.enter(out, c, i, -1, stop=H2[2] * (1 + BUF), tp_R=2.0, hold=HOLD, tag=FAMILY)
    return out


run = E.run_with(day_trades)

if __name__ == "__main__":
    E.main(__file__, FAMILY, run)
