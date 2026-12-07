# -*- coding: utf-8 -*-
"""
g019_alligator_fractal — Bill Williams 악어(Alligator) + 프랙탈 돌파 (Trading Chaos)

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-ALLIGATOR-FRACTAL
  규칙: 5분봉 중간가 med=(고+저)/2. 턱(jaw)=SMMA(13) 를 8봉 앞으로 이동, 이빨(teeth)=SMMA(8) 5봉, 입술(lips)=SMMA(5) 3봉 (봉 i 에서 쓰는 값 = SMMA[i−shift], 미래 값 아님).
        SMMA 는 전일 포함 직전 3거래일 5분봉으로 예열(시작값 = 첫 n 봉 평균, 이후 SMMA = (이전×(n−1)+med)/n).
        프랙탈 = 5봉(j−2..j+2) 가운데 봉 j 의 고가(저가)가 양쪽 2봉보다 높은(낮은) 것, j+2 봉이 끝나야 확정. 상향 프랙탈은 그 고가가 그 시점 이빨 위, 하향 프랙탈은 이빨 아래일 때만 유효.
        롱 신호: 입술 > 이빨 > 턱(악어 깨어남, 봉 i 의 값)이고 봉 i 종가가 마지막 유효 상향 프랙탈 고가 위로 처음 마감 → 다음 봉 시가 진입. 숏은 대칭(입술<이빨<턱, 종가가 마지막 유효 하향 프랙탈 저가 아래).
        손절 = 마지막 확정된 반대 프랙탈 가격(롱: 하향 프랙탈 저가, 숏: 상향 프랙탈 고가; 0.5%~4% 밖이면 건너뜀), 청산 = 5분봉 종가에서 입술이 이빨을 반대로 넘으면(롱: 입술<이빨) 그 봉 종가 청산, 15:55. 신호 m 30~330. 하루 1회.
  값의 출처: Bill Williams 'Trading Chaos'(1995) — 악어 13·8·5 / 이동 8·5·3, 중간가 SMMA, 5봉 프랙탈, 이빨 밖 프랙탈 무효. 금·FX 트레이더가 흔히 쓰는 규칙 그대로(SOXL 5분봉에 적용만).
  왜 통할 것 같은가: 악어가 깨어난 방향으로 프랙탈을 돌파하면 추세 시작을 잡는다는 규칙.
  왜 안 통할 것 같은가: 5분봉 SMMA 가 개장 갭·장중 급변에 늦고, SOXL 의 5분 프랙탈은 너무 잦아 가짜 돌파가 많다(e-DONCHIAN·SUPERTREND 같은 추세 지표는 E 에서 모두 음수).
  사후 착시 위험: 낮음.
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-ALLIGATOR-FRACTAL"
WIN_A, WIN_B = 30, 330


def smma(x, n):
    out = [None] * len(x)
    if len(x) < n:
        return out
    a = sum(x[:n]) / n
    out[n - 1] = a
    for i in range(n, len(x)):
        a = (a * (n - 1) + x[i]) / n
        out[i] = a
    return out


def shifted(s, k, i):
    j = i - k
    return s[j] if j >= 0 else None


def day_trades(by_day, d):
    days_all = sorted(by_day)
    bs, i0 = T.bars_hist(by_day, days_all, d, 5, back=3)
    n = len(bs)
    if i0 >= n:
        return []
    med = [(b["h"] + b["l"]) / 2 for b in bs]
    sj, st_, sl = smma(med, 13), smma(med, 8), smma(med, 5)

    def gator(i):
        j, t, l = shifted(sj, 8, i), shifted(st_, 5, i), shifted(sl, 3, i)
        if j is None or t is None or l is None:
            return None
        return j, t, l
    up_fr, dn_fr = None, None     # (가격)
    used_up = used_dn = None
    b1 = by_day[d]
    # 프랙탈은 전일 봉도 포함해 순서대로 확정
    for i in range(2, n - 1):
        # i-2 봉의 프랙탈이 i 봉에서 확정
        j = i - 2
        if j >= 2:
            if bs[j]["h"] > max(bs[j - 2]["h"], bs[j - 1]["h"], bs[j + 1]["h"], bs[j + 2]["h"]):
                g = gator(i)
                if g and bs[j]["h"] > g[1]:
                    up_fr = bs[j]["h"]
                    used_up = None
            if bs[j]["l"] < min(bs[j - 2]["l"], bs[j - 1]["l"], bs[j + 1]["l"], bs[j + 2]["l"]):
                g = gator(i)
                if g and bs[j]["l"] < g[1]:
                    dn_fr = bs[j]["l"]
                    used_dn = None
        if i < i0:
            continue
        b = bs[i]
        if not (WIN_A <= b["m"] <= WIN_B):
            continue
        g = gator(i)
        if g is None:
            continue
        jaw, teeth, lips = g
        side = 0
        if lips > teeth > jaw and up_fr is not None and b["c"] > up_fr and dn_fr is not None:
            side, stop = 1, dn_fr
        elif lips < teeth < jaw and dn_fr is not None and b["c"] < dn_fr and up_fr is not None:
            side, stop = -1, up_fr
        if not side:
            continue
        # 청산용: 5분봉 종가 시점의 (입술, 이빨) 표
        tab = {}
        for k in range(i + 1, n):
            gk = gator(k)
            if gk:
                tab[bs[k]["m"]] = (gk[2], gk[1])

        def exit_fn(k, x, side=side, tab=tab):
            m = G.bar_m(x)
            if (m + 1) % 5 != 0:
                return False
            q = tab.get(m - 4)    # 이 1분봉이 끝나며 완성되는 5분봉의 시작 m
            if q is None:
                return False
            return (q[0] < q[1]) if side > 0 else (q[0] > q[1])
        t = T.trade(b1, d, b["m"] + 5, side, stop=stop, hold=400, exit_fn=exit_fn, tag=FAMILY)
        return [t] if t else []
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
