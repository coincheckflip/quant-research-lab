# -*- coding: utf-8 -*-
"""
g014_smt_div — ICT SMT Divergence(상관 자산 간 신고가 불일치) — SOXL 이 새 고가/저가를 만드는데 QQQ 는 못 만들면 반대 방향

[결과 보기 전에 고정한 값]
  계열(FAMILY): G-SMT-DIV
  규칙: 5분봉 i 가 끝난 시점(정규장 m 60~300). SOXL 봉 i 의 고가가 그날 앞선 모든 SOXL 봉 고가보다 높은데(새 고가) QQQ 봉 i 의 고가는 그날 앞선 QQQ 봉 고가들의 최고 이하면(새 고가 아님)
        그리고 SOXL 봉 i 가 음봉(c<o)이면 → 숏, 다음 봉 시가 진입. 새 저가 ↔ QQQ 새 저가 아님 + 양봉이면 롱(대칭).
        손절 = SOXL 극값(봉 i 의 고가 / 저가) ±0.1%, 익절 = 손절폭의 2배(tp_R=2), 15:55 강제 청산. 하루 1회.
  값의 출처: ICT(Inner Circle Trader) SMT Divergence — ES·NQ(또는 EURUSD·DXY)의 신고가 불일치를 스마트머니 유동성 사냥 신호로 사용. 'QQQ 가 확인 못하면' 정의 그대로, 2R 목표는 ICT 일반 목표(1:2 이상).
  왜 통할 것 같은가: 모기 자산 QQQ 가 확인하지 않는 SOXL 의 신고가는 지속력이 약해 되돌림이 크다는 가설.
  왜 안 통할 것 같은가: SOXL 은 QQQ 의 약 3배 변동성이라 SOXL 만 신고가를 내는 일이 흔하고(QQQ 보다 먼저 가는 선행), 이는 '불일치' 가 아니라 단순 베타 차이일 수 있다. 신호가 너무 잦으면 우연한 반전도 많다.
  사후 착시 위험: 낮음 (e-leadlag 는 선행·후행 상관, 이건 신고가 불일치).
  같은 계열 몇 번째: 1번째
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g_common as G  # noqa: E402
import harness as H   # noqa: E402
import lib_ta as T    # noqa: E402

FAMILY = "G-SMT-DIV"
WIN_A, WIN_B = 60, 300
PAD = 0.001
_q = {}


def qqq():
    if "d" not in _q:
        _q["d"] = H.all_days("QQQ")[0]
    return _q["d"]


def day_trades(by_day, d):
    qd = qqq()
    if d not in qd:
        return []
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    q5 = {b["m"]: b for b in T.bars(qd[d], d, 5)}
    for i in range(1, len(b5) - 1):
        b = b5[i]
        if not (WIN_A <= b["m"] <= WIN_B) or b["m"] not in q5:
            continue
        prior_q = [q5[x["m"]] for x in b5[:i] if x["m"] in q5]
        if len(prior_q) < i:
            continue
        hi_prev = max(x["h"] for x in b5[:i])
        lo_prev = min(x["l"] for x in b5[:i])
        qh_prev = max(x["h"] for x in prior_q)
        ql_prev = min(x["l"] for x in prior_q)
        qb = q5[b["m"]]
        if b["h"] > hi_prev and qb["h"] <= qh_prev and b["c"] < b["o"]:
            side, stop = -1, b["h"] * (1 + PAD)
        elif b["l"] < lo_prev and qb["l"] >= ql_prev and b["c"] > b["o"]:
            side, stop = 1, b["l"] * (1 - PAD)
        else:
            continue
        t = T.trade(b1, d, b["m"] + 5, side, stop=stop, tp_R=2.0, hold=400, tag=FAMILY)
        return [t] if t else []
    return []


if __name__ == "__main__":
    G.main(__file__, FAMILY, day_trades)
