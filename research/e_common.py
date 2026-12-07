# -*- coding: utf-8 -*-
"""
research/e_common.py — 트랙 E 가설 파일 공용 뼈대 (클라우드가 만든 새 파일, 2026-10-04).
lib_ta.py 위에 얹은 얇은 도구다. e001 을 잠그기 전에 고정했고, 이후 수정하지 않는다(수정하면 이전 가설의 의미가 바뀐다).
미래 정보 금지: ctx 의 일봉 레벨은 전날까지, 프리마켓은 개장 전 값, vwap 은 i 번째 봉이 끝난 시점의 값(i 포함).
"""
import argparse
from datetime import timedelta

import harness as H
import lib_ta as T


def day_ctx(by_day, d):
    """그날 맥락. 없는 값은 None. b5 = 정규장 5분봉(m = 봉 시작 분), vw = 봉 i 가 끝난 시점의 누적 VWAP."""
    b1 = by_day[d]
    b5 = T.bars(b1, d, 5)
    vw, sd = T.vwap_bands(b5)
    pdv = T.prev_ohlc(d)
    pv = T.prev_days(d, 1)
    return dict(d=d, b1=b1, b5=b5, vw=vw, vsd=sd, open=b1[0][1], pd=pdv,
                prev_d=pv[0] if pv else None, pm=T.premarket(d))


def enter(out, c, i, side, stop=None, target=None, tp_R=None, tp=None, hold=120, exit_fn=None, tag="", sd=None):
    """b5[i] 가 끝난 뒤 다음 5분봉 시작에 진입. 이미 포지션이 있으면(앞 매매 청산 전) 안 함. 성공하면 out 에 추가하고 매매 반환."""
    b5 = c["b5"]
    if i + 1 >= len(b5):
        return None
    m_in = b5[i]["m"] + 5
    if out and T.t_utc(c["d"], m_in) < out[-1]["t_out"]:
        return None
    t = T.trade(c["b1"], c["d"], m_in, side, stop=stop, sd=sd, target=target, tp=tp, tp_R=tp_R, hold=hold,
                exit_fn=exit_fn, tag=tag)
    if t:
        out.append(t)
    return t


def next_open(c, i):
    """b5[i] 다음 봉의 시가(= 진입가). 없으면 None"""
    return c["b5"][i + 1]["o"] if i + 1 < len(c["b5"]) else None


def run_with(day_fn):
    def run(by_day, days):
        tr = []
        for d in days:
            tr += day_fn(by_day, d)
        return tr
    return run


def main(path, family, run):
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="full", choices=["smoke", "full"])
    a = ap.parse_args()
    if a.period == "smoke":
        by_day, days = H.data("smoke")
        tr = run(by_day, days)
        print(f"smoke {len(days)}일 {len(tr)}회",
              [(str(t['date']), t['side'], t['why'], round(t['R'], 2)) for t in tr])
    else:
        H.guard(path)
        by_day, days = H.data("full")
        _, days_old = H.data("old")
        H.judge_e(path, run(by_day, days), run(by_day, days_old), family=family)
