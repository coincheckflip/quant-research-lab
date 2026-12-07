# -*- coding: utf-8 -*-
"""
engine/data.py — 탐색 엔진용 하루 단위 데이터 준비 (설정 세션 2026-10-05)

미래 정보 규칙 (엔진 전체가 지킨다)
  · 일봉 맥락(전일 종가·고저·ATR·50일선·NR7·과거 20일 평균)은 그날 이전 날짜만 쓴다.
  · 장중 값(VWAP·EMA·RSI·ATR·노이즈 경계·그날 고저)은 '그 봉이 끝난 시점까지'만 쓴다.
  · 진입은 신호 5분봉이 끝난 다음 분부터.
"""
import math
from datetime import date

import numpy as np

import harness as H

M = H.M
OPEN_M = M.OPEN_M
EOD_M = 385        # 15:55 ET (정규장 시작부터 분) — 이 분의 시가에 강제 청산
LAST_ENTRY_M = 360  # 15:30 이후 진입 금지


class Day:
    __slots__ = ("d", "m", "o", "h", "l", "c", "v", "vw1", "b5", "b5list", "ctx", "bars")


def _ema(x, n):
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    k = 2 / (n + 1)
    e = float(np.mean(x[:n]))
    out[n - 1] = e
    for i in range(n, len(x)):
        e = x[i] * k + e * (1 - k)
        out[i] = e
    return out


def _rsi(x, n=14):
    out = np.full(len(x), np.nan)
    if len(x) <= n:
        return out
    d = np.diff(x)
    g, l = np.clip(d, 0, None), np.clip(-d, 0, None)
    ag, al = g[:n].mean(), l[:n].mean()
    out[n] = 100 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n + 1, len(x)):
        ag = (ag * (n - 1) + g[i - 1]) / n
        al = (al * (n - 1) + l[i - 1]) / n
        out[i] = 100 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def _atr(h, l, c, n=14):
    out = np.full(len(c), np.nan)
    if len(c) < n + 1:
        return out
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    a = tr[1:n + 1].mean()
    out[n] = a
    for i in range(n + 1, len(c)):
        a = (a * (n - 1) + tr[i]) / n
        out[i] = a
    return out


def _tf_bars(hist, bnow):
    """봉 목록(그날) + 예열(직전 날들) → 지표 붙은 배열 dict"""
    hb = [x for day in hist for x in day]
    nh = len(hb)
    allb = hb + bnow
    c = np.array([x["c"] for x in allb])
    h = np.array([x["h"] for x in allb])
    l = np.array([x["l"] for x in allb])
    return dict(m=np.array([x["m"] for x in bnow]), o=np.array([x["o"] for x in bnow]), h=h[nh:], l=l[nh:],
                c=c[nh:], v=np.array([x["v"] for x in bnow]), vw=np.array(M.vwap_series(bnow)),
                ema20=_ema(c, 20)[nh:], rsi=_rsi(c, 14)[nh:], atr=_atr(h, l, c, 14)[nh:])


def build(start=date(2024, 10, 1), end=None, verbose=True, tfs=(5,)):
    """전 기간 Day 목록. 봉 지표는 직전 3일을 이어 붙여 예열한다.
    tfs: 신호 봉 길이(분). 5 는 항상 D.b5 / D.b5list. 모든 길이는 D.bars[tf] = (배열 dict, 봉 list)."""
    tfs = tuple(sorted(set(tfs) | {5}))
    by, ds = H.all_days()
    ds = [d for d in ds if d >= start and (end is None or d <= end)]
    allds = sorted(by)
    # 일봉
    dl = {}
    for d in allds:
        b = by[d]
        dl[d] = (b[0][1], max(x[2] for x in b), min(x[3] for x in b), b[-1][4], sum(x[5] for x in b),
                 sum(x[5] for x in b[:30]), max(x[2] for x in b[:30]) - min(x[3] for x in b[:30]))
    idx = {d: i for i, d in enumerate(allds)}
    days = []
    hist = {tf: [] for tf in tfs}   # 직전 날들의 봉 (예열)

    def push(bt):
        for tf in tfs:
            hist[tf] = (hist[tf] + [bt[tf]])[-3:]
    for d in allds:
        b = by[d]
        bt = {tf: M.rth_bars(b, d, tf) for tf in tfs}
        b5 = bt[5]
        if d < start or (end is not None and d > end):
            push(bt)
            continue
        k = idx[d]
        prev = allds[max(0, k - 120):k]
        if len(prev) < 50:
            push(bt)
            continue
        D = Day()
        D.d = d
        D.m = np.array([M.et_min(x[0])[1] - OPEN_M for x in b], dtype=np.int16)
        D.o = np.array([x[1] for x in b])
        D.h = np.array([x[2] for x in b])
        D.l = np.array([x[3] for x in b])
        D.c = np.array([x[4] for x in b])
        D.v = np.array([x[5] for x in b])
        tp = (D.h + D.l + D.c) / 3
        cv = np.cumsum(D.v)
        D.vw1 = np.where(cv > 0, np.cumsum(tp * D.v) / np.maximum(cv, 1), D.c)
        # 봉 + 예열
        D.bars = {tf: (_tf_bars(hist[tf], bt[tf]), bt[tf]) for tf in tfs}
        D.b5, D.b5list = D.bars[5]
        # 일봉 맥락 (전날까지)
        p = prev[-1]
        pc, ph, pl = dl[p][3], dl[p][1], dl[p][2]
        closes = [dl[x][3] for x in prev]
        trs = [max(dl[b_][1] - dl[b_][2], abs(dl[b_][1] - dl[a_][3]), abs(dl[b_][2] - dl[a_][3]))
               for a_, b_ in zip(prev[:-1], prev[1:])]
        atr10 = float(np.mean(trs[-10:]))
        atr10_hist = [float(np.mean(trs[i - 10:i])) for i in range(10, len(trs) + 1)]
        rng7 = [dl[x][1] - dl[x][2] for x in prev[-7:]]
        # 노이즈 영역: 직전 14일 같은 분의 |종가/시가-1| 평균 (분 단위 0..389)
        sig = np.zeros(390)
        cnt = np.zeros(390)
        for x in prev[-14:]:
            bx = by[x]
            o0 = bx[0][1]
            for t, o_, h_, l_, c_, v_ in bx:
                mm = M.et_min(t)[1] - OPEN_M
                if 0 <= mm < 390:
                    sig[mm] += abs(c_ / o0 - 1)
                    cnt[mm] += 1
        sig = np.where(cnt > 0, sig / np.maximum(cnt, 1), np.nan)
        D.ctx = dict(pc=pc, ph=ph, pl=pl, open=D.o[0], gap=D.o[0] / pc - 1,
                     sma50_up=pc > float(np.mean(closes[-50:])),
                     atr10p=atr10 / pc, atr_hi=atr10 > float(np.median(atr10_hist[-60:])),
                     nr7=rng7[-1] == min(rng7),
                     vol30_avg=float(np.mean([dl[x][5] for x in prev[-20:]])),
                     ib30_avg=float(np.mean([dl[x][6] for x in prev[-20:]])),
                     noise=sig, weekday=d.weekday(),
                     prev_up=dl[p][3] > dl[p][0], gap_in=pl <= D.o[0] <= ph,
                     ret5=pc / closes[-5] - 1,
                     hi20h=max(dl[x][1] for x in prev[-20:]), lo20l=min(dl[x][2] for x in prev[-20:]),
                     hi20c=max(closes[-21:-1]), lo20c=min(closes[-21:-1]),
                     prev_c1=np.array([x[4] for x in by[p][-200:]], dtype=np.float64),
                     hist=[(x, np.array([y[2] for y in by[x]]), np.array([y[3] for y in by[x]]), np.array([y[5] for y in by[x]], dtype=np.float64)) for x in prev[-6:]],
                     **_ext_ctx(d, p.isoformat() if hasattr(p, 'isoformat') else str(p)))
        days.append(D)
        push(bt)
    if verbose:
        print(f"  엔진 데이터: {len(days)}일 ({days[0].d} ~ {days[-1].d})")
    return days


def _load_ext():
    """외부 일봉(VIX·VIX9D 종가)·실적 반응일. 필터는 '전날 종가까지'만 쓴다(v3)."""
    import csv
    import os
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data_ext")
    ext = {}
    for nm in ("VIX", "VIX9D"):
        try:
            with open(os.path.join(base, "daily", nm + ".csv")) as f:
                ext[nm] = {r["date"]: float(r["Close"]) for r in csv.DictReader(f)}
        except Exception:
            ext[nm] = {}
    try:
        with open(os.path.join(base, "earnings.csv")) as f:
            ext["earn"] = sorted({r["reported_date"] for r in csv.DictReader(f)})
    except Exception:
        ext["earn"] = []
    return ext


_EXT = None


def _ext_ctx(d, closes_dates):
    """d 이전(전날까지)의 VIX 수준·단기공포·실적 반응일 여부"""
    global _EXT
    if _EXT is None:
        _EXT = _load_ext()
    ds = d.isoformat()
    out = dict(vix_hi=False, vix_calm=False, vix9_fear=False, earn_react=False)
    vx = sorted(k for k in _EXT["VIX"] if k < ds)
    if len(vx) >= 21:
        last = _EXT["VIX"][vx[-1]]
        avg20 = float(np.mean([_EXT["VIX"][k] for k in vx[-21:-1]]))
        out["vix_hi"] = last > avg20
        out["vix_calm"] = last < avg20
        v9 = _EXT["VIX9D"].get(vx[-1])
        out["vix9_fear"] = bool(v9 and v9 / last > 1.0)
    # 반응일: 발표일 다음 거래일 = 발표일 < d 이고 d 이전 마지막 거래일이 발표일 이상
    prevd = closes_dates
    out["earn_react"] = any(prevd <= e < ds for e in _EXT["earn"])
    return out


def minute_index(D, m):
    """그날 1분봉 배열에서 정규장 m 분 이상인 첫 위치(없으면 None)"""
    i = int(np.searchsorted(D.m, m))
    return i if i < len(D.m) else None


def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))
