# -*- coding: utf-8 -*-
"""
research/g_common.py — 트랙 G 가설 파일 공용 뼈대 (클라우드가 만든 새 파일, 2026-10-04). g001 을 잠그기 전에 고정했고 이후 수정하지 않는다.
· sim(): 손절선 없이 '지표 청산'만으로 나가는 매매 (논문 규칙 중 손절 대신 신호 청산을 쓰는 것용). T.trade 와 같은 진입·15:55 강제 청산·비용,
  R = (손익% − 비용) / sd (sd 는 R 단위만 정한다 — 손절이 아님, 그래서 −1R 보다 크게 잃을 수 있다).
· main(): smoke / 판정(H.judge_f, oos 날짜만).
미래 정보 금지: 호출하는 가설 파일이 지킨다(완성된 봉까지만, 진입은 다음 봉 시가).
"""
import argparse
from datetime import timedelta

import harness as H
import lib_ta as T

M = H.M


def sim(b1, d, m_in, side, sd, exit_fn, tag="", cost=H.COST, smin=0.005, smax=0.04, strict=False):
    """m_in 분 1분봉 시가 진입, 손절 없음, exit_fn(k, x) 이 True 면 그 봉 종가 청산, 15:55 ET 강제 청산.
    sd < smin 이면 strict=False 는 smin 으로 올리고, strict=True 는 매매 안 함. sd > smax 이면 매매 안 함."""
    if m_in < 0 or m_in > T.LAST_ENTRY_M:
        return None
    t_in = T.t_utc(d, m_in)
    after = [x for x in b1 if x[0] >= t_in]
    if not after or (after[0][0] - t_in) >= timedelta(minutes=2):
        return None
    e = after[0][1]
    if sd is None or sd <= 0 or sd > smax or (strict and sd < smin):
        return None
    sd = max(sd, smin)
    t_end = T.t_utc(d, T.EOD_M)
    last = None
    for k, x in enumerate(after):
        if x[0] >= t_end:
            break
        last = x
        if exit_fn is not None and exit_fn(k, x):
            return T._res(d, side, e, x[4], sd, cost, m_in, t_in, x[0], "지표 청산", tag)
    if last is None:
        return None
    return T._res(d, side, e, last[4], sd, cost, m_in, t_in, last[0], "시간 청산", tag)


def bar_m(x):
    """1분봉 x 의 정규장 시작부터 분"""
    return M.et_min(x[0])[1] - M.OPEN_M


def run_oos(day_fn, smoke=False):
    by, days = H.data("smoke" if smoke else "oos")
    tr = []
    for d in days:
        tr += day_fn(by, d)
    return tr


def main(path, family, day_fn):
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="full", choices=["smoke", "full"])
    a = ap.parse_args()
    if a.period == "smoke":
        tr = run_oos(day_fn, smoke=True)
        print(f"smoke {len(tr)}회", [(str(t['date']), t['side'], t['why'], round(t['R'], 2)) for t in tr][:12])
    else:
        H.guard(path)
        H.judge_f(path, run_oos(day_fn), family=family)
