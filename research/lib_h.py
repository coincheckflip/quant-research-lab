# -*- coding: utf-8 -*-
"""
research/lib_h.py — 트랙 H '실제 매매 조건' 공용 도구 (설정 세션 2026-10-05, 수정 금지)
==============================================================================
사용자 실제 환경 (2026-10-05): 비트겟 SOXLUSDT 무기한 선물. 지정가 진입, 주말·펀딩 정산 넘기는 보유 없음,
손절폭 2~3% 도 괜찮음(근거가 있으면), 하루 1회 정도, 레버리지는 거래소에서 설정.
수수료: 메이커 0.02% · 테이커 0.06% (비트겟 표준) → 지정가 진입 + 시장가 손절 = 왕복 약 0.08% (H.COST_H).

1) trade_limit : 지정가 진입. 가격이 지정가에 '닿아야' 체결된다(닿지 않으면 매매 없음 — 놓친 매매도 그대로 반영).
2) R_at_cost   : 같은 매매를 다른 비용으로 다시 계산.
3) sim_account : 매매 목록 → 계좌 곡선(1회 위험 %, 레버리지 상한). 1,500만 원 → 1억 도달 여부·최대 낙폭.
"""
from datetime import timedelta

import harness as H
import lib_ta as T

COST_H = 0.0008      # 왕복: 메이커 진입 0.02% + 테이커 청산 0.06%
COST_H2 = 0.0016     # 점검용 두 배


def trade_limit(b1, d, m_place, side, limit, valid=30, stop=None, sd=None, target=None, tp=None, tp_R=None,
                hold=120, cost=COST_H, smin=0.005, smax=0.04, tag=""):
    """정규장 m_place 분에 지정가 주문을 넣는다(그 시각 이전 정보로 정한 가격). valid 분 안에
    롱은 저가 ≤ limit, 숏은 고가 ≥ limit 이면 체결. 체결가 = limit (그 분 시가가 이미 더 유리하면 시가).
    손절: stop(가격) 또는 sd(체결가 대비 비율). 익절: target·tp·tp_R 중 하나. 체결 분에도 손절을 먼저 확인(보수적).
    hold 는 체결 시각부터. 15:55 강제 청산. 체결 안 되면 None."""
    if m_place < 0 or m_place > T.LAST_ENTRY_M:
        return None
    t0 = T.t_utc(d, m_place)
    t_end_fill = t0 + timedelta(minutes=valid)
    fill_i, e = None, None
    for i, x in enumerate(b1):
        t, o, h, l, c, v = x
        if t < t0:
            continue
        if t >= t_end_fill or t >= T.t_utc(d, T.LAST_ENTRY_M):
            break
        if side > 0 and l <= limit:
            fill_i, e = i, min(o, limit)
            break
        if side < 0 and h >= limit:
            fill_i, e = i, max(o, limit)
            break
    if fill_i is None:
        return None
    if stop is not None:
        sd = side * (e - stop) / e
    if sd is None or sd <= 0 or sd > smax:
        return None
    sd = max(sd, smin)
    stp = e * (1 - side * sd)
    if target is not None:
        tgt = target if side * (target - e) > 0 else None
        if tgt is None:
            return None
    elif tp is not None:
        tgt = e * (1 + side * tp)
    elif tp_R is not None:
        tgt = e * (1 + side * tp_R * sd)
    else:
        tgt = None
    t_in = b1[fill_i][0]
    t_end = min(t_in + timedelta(minutes=hold), T.t_utc(d, T.EOD_M))
    last = None
    for x in b1[fill_i:]:
        t, o, h, l, c, v = x
        if t >= t_end:
            break
        last = x
        first = t == t_in
        if (l <= stp) if side > 0 else (h >= stp):
            px = stp if first else (min(o, stp) if side > 0 else max(o, stp))
            return T._res(d, side, e, px, sd, cost, m_place, t_in, t, "손절", tag)
        if tgt is not None and ((h >= tgt) if side > 0 else (l <= tgt)):
            return T._res(d, side, e, tgt, sd, cost, m_place, t_in, t, "익절", tag)
    if last is None:
        return None
    return T._res(d, side, e, last[4], sd, cost, m_place, t_in, last[0], "시간 청산", tag)


def R_at_cost(t, cost, base_cost=H.COST):
    """비용 base_cost 로 계산된 매매 t 의 R 을 다른 비용으로. (t 에 sd 필요)"""
    return t["R"] + (base_cost - cost) / t["sd"]


def sim_account(trades, start=15_000_000, risk=0.02, max_lev=20.0, goal=100_000_000):
    """1회 위험 = 계좌의 risk (손절 시 잃는 비율, 비용 포함 R 기준). 포지션 크기 = risk·계좌 / sd,
    단 레버리지 상한 max_lev 를 넘지 않게(그때는 실제 위험이 줄어든다). 시간순 복리.
    반환 dict(final, max_dd, reached_goal_on, n)."""
    eq, peak, mdd, hit = float(start), float(start), 0.0, None
    for t in sorted(trades, key=lambda x: (x["date"], str(x.get("t_in", "")))):
        r = min(risk, max_lev * t["sd"]) if t.get("sd") else risk
        eq *= (1 + r * t["R"])
        if eq <= 0:
            eq = 0.0
        peak = max(peak, eq)
        mdd = min(mdd, eq / peak - 1)
        if hit is None and eq >= goal:
            hit = t["date"]
        if eq == 0:
            break
    return dict(final=eq, max_dd=mdd, reached_goal_on=hit, n=len(trades))


def sim_fixed_lev(trades, lev=3.0, start=15_000_000, goal=100_000_000):
    """사용자 방식: 계좌 전체를 lev 배로 매번 진입(손절 한 번 = 계좌 lev×손절폭 손실). 시간순 복리."""
    eq, peak, mdd, hit, streak, mstreak = float(start), float(start), 0.0, None, 0, 0
    for t in sorted(trades, key=lambda x: (x["date"], str(x.get("t_in", "")))):
        eq *= max(0.0, 1 + lev * t["sd"] * t["R"])
        peak = max(peak, eq)
        mdd = min(mdd, eq / peak - 1 if peak else -1)
        streak = streak + 1 if t["R"] < 0 else 0
        mstreak = max(mstreak, streak)
        if hit is None and eq >= goal:
            hit = t["date"]
    return dict(final=eq, max_dd=mdd, reached_goal_on=hit, max_losing_streak=mstreak)


def report_accounts(trades, label=""):
    """계좌 시뮬레이션: 사용자 방식(계좌 전체 2·3배) + 1회 위험 1·2·3%"""
    for lev in (2.0, 3.0):
        s = sim_fixed_lev(trades, lev)
        print(f"  {label} 전체 {lev:.0f}배: 1,500만 → {s['final'] / 1e4:,.0f}만 원 · 최대 낙폭 {s['max_dd']:.0%}"
              f" · 최장 연패 {s['max_losing_streak']}" + (f" · 1억 도달 {s['reached_goal_on']}" if s['reached_goal_on'] else ""))
    for r in (0.01, 0.02, 0.03):
        s = sim_account(trades, risk=r)
        print(f"  {label} 1회 위험 {r:.0%}: 1,500만 → {s['final'] / 1e4:,.0f}만 원 · 최대 낙폭 {s['max_dd']:.0%}"
              + (f" · 1억 도달 {s['reached_goal_on']}" if s['reached_goal_on'] else ""))
