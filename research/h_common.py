# -*- coding: utf-8 -*-
"""
research/h_common.py — 트랙 H '실제 매매 조건' 가설 파일 공용 뼈대 (클라우드가 만든 새 파일, 2026-10-05).
h101 을 잠그기 전에 고정했고 이후 수정하지 않는다.
· ctx(by, d)            : 그날 1분봉·5분봉·VWAP 시리즈
· pull_cands(...)       : ② 신호(soxl_monitor.pull_at, 기본 RULE; use_pc=True 면 d001 처럼 전일 종가 기준도 합침)를 시간순 후보로
· one_per_day(...)      : 후보(지정가 주문) 목록을 시간순으로 넣어 본다. 체결되면 그날은 끝(하루 1회). 체결 안 된 주문이 유효한 동안엔 새 주문을 안 낸다.
· trend50(d)            : 전일 종가가 직전 50거래일 종가 평균 위면 +1, 아래면 −1 (그날 미포함)
· main()                : smoke / 판정(H.judge_h, oos 날짜만; 비용 0.08%)
미래 정보 금지: 호출하는 가설 파일이 지킨다(완성된 봉까지만 보고 그 다음 분에 주문을 낸다).
"""
import argparse

import harness as H
import lib_h as LH
import lib_ta as T

M = H.M
FAM_MAX = 3


def ctx(by, d):
    b1 = by[d]
    b5 = M.rth_5m(b1, d)
    vw = M.vwap_series(b5)
    return b1, b5, vw


def trend50(d):
    pc = T.prev_ohlc(d)
    sma = T.daily_sma(d, 50)
    if pc is None or sma is None:
        return 0
    return 1 if pc["c"] > sma else -1


def pull_cands(b5, vw, d, use_pc=False, rule=None, sides=(1, -1)):
    """② 신호 후보를 시간순으로 낸다: (i, side, ref). 방향별 첫 신호만(② 와 같음)."""
    base = rule or M.RULE
    pc = T.prev_ohlc(d)
    rule_pc = dict(base, anchor="pc", pc=pc["c"]) if (use_pc and pc) else None
    done = {1: False, -1: False}
    for i in range(len(b5) - 1):
        for side in sides:
            if done[side]:
                continue
            ref = M.pull_at(b5, vw, i, side, base)
            if ref is None and rule_pc is not None:
                ref = M.pull_at(b5, vw, i, side, rule_pc)
            if ref is None:
                continue
            done[side] = True
            yield i, side, ref


def one_per_day(b1, d, cands, tag="", **fixed):
    """cands: 시간순 dict(m_place, side, limit, [stop|sd], [valid, tp, tp_R, target, hold, smin, smax]) 목록(제너레이터 가능).
    fixed 는 trade_limit 에 줄 기본값(후보 값이 우선). 체결되면 그 매매를 돌려주고 끝."""
    pending = -1
    for c in cands:
        if c["m_place"] < pending:
            continue
        kw = dict(fixed)
        kw.update({k: v for k, v in c.items() if k not in ("m_place", "side", "limit")})
        t = LH.trade_limit(b1, d, c["m_place"], c["side"], c["limit"], tag=tag, **kw)
        if t:
            return t
        pending = c["m_place"] + kw.get("valid", 30)
    return None


def run_oos(day_fn, smoke=False):
    by, days = H.data("smoke" if smoke else "oos")
    tr = []
    for d in days:
        r = day_fn(by, d)
        if r:
            tr += r if isinstance(r, list) else [r]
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
        H.judge_h(path, run_oos(day_fn), family=family)
