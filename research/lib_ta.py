# -*- coding: utf-8 -*-
"""
research/lib_ta.py — 트랙 E 공용 도구: 보조지표 · 지지/저항 레벨 · 매매 시뮬레이터 (설정 세션 2026-10-04)
==============================================================================
클라우드는 이 파일을 고치지 않는다(판정의 일부: 매매 계산이 여기 있다). 필요한 지표가 없으면 가설 파일 안에 직접 만든다.

미래 정보 금지 규칙 (이 도구들이 지키는 것)
  · 일봉 레벨(전일 고가·저가·종가, 피벗, 볼륨 프로파일, 일봉 ATR·이동평균)은 '그날 이전' 날짜만 쓴다.
  · 장중 지표는 '완성된 봉'까지만 쓴다. i 번째 봉을 보고 정한 진입은 i+1 번째 봉 시작(= 봉의 m + n 분)에 한다.
  · 프리마켓 레벨은 04:00~09:29 ET 봉으로 계산하므로 09:30 개장 전에 아는 값이다.

시간: 'm' = 정규장 시작(09:30 ET)부터 몇 분. 09:30 = 0, 10:00 = 30, 12:00 = 150, 15:55 = 385.
봉: dict(m, o, h, l, c, v) — M.rth_bars 와 같은 모양. 1분봉 원본 b1 = [(t_utc, o, h, l, c, v), ...].

매매: trade(b1, d, m_in, side, stop=..., target=... | tp=... | tp_R=..., hold=120, exit_fn=None)
  · m_in 분의 1분봉 시가에 진입. 손절 먼저 확인(같은 1분봉에 손절·익절이 다 닿으면 손절) — soxl_monitor.track 과 같은 보수적 계산.
  · R = (손익% − 비용) / 손절폭%. 손절폭은 smin~smax(기본 0.5%~4%) 밖이면 매매 안 함(smin 아래면 smin 으로 올림).
  · 15:55 ET 에는 무조건 청산(밤샘 없음). 진입은 15:30 ET(m=360) 전까지만.
"""
import csv
import math
from datetime import datetime, timedelta

import harness as H

M = H.M
EOD_M = 385          # 15:55 ET 강제 청산
LAST_ENTRY_M = 360   # 15:30 ET 이후 진입 금지
PRE_START = 240      # 04:00 ET (ET 자정부터 분)

# ── 시간 ───────────────────────────────────────────────


def t_utc(d, m):
    """날짜 d, 정규장 시작부터 m 분 → UTC datetime"""
    return (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + m)).astimezone(M.UTC)


def bars(b1, d, n=5):
    """그날 정규장 n분봉 (완성된 봉만). n 은 1·3·5·15·30 등"""
    if n == 1:
        out = []
        for t, o, h, l, c, v in b1:
            _, mm = M.et_min(t)
            out.append(dict(m=mm - M.OPEN_M, o=o, h=h, l=l, c=c, v=v))
        return out
    return M.rth_bars(b1, d, n)


def bars_hist(by_day, days_all, d, n=5, back=3):
    """지표 예열용: 직전 back 거래일 + 그날의 n분봉을 이어 붙인 목록과, 그날 첫 봉의 위치.
    반환 (bs, i0). bs[k]['d'] 에 날짜가 들어 있다. 지표는 bs 전체로 계산하고 i0 부터 신호를 본다."""
    k = days_all.index(d)
    bs = []
    for dd in days_all[max(0, k - back):k + 1]:
        for b in bars(by_day[dd], dd, n):
            b = dict(b)
            b["d"] = dd
            bs.append(b)
    i0 = next(i for i, b in enumerate(bs) if b["d"] == d) if any(b["d"] == d for b in bs) else len(bs)
    return bs, i0


# ── 일봉 (정규장 기준) ─────────────────────────────────
_daily = {}


def daily():
    """{date: dict(o,h,l,c,v)} 정규장 일봉 (전 기간), 날짜 목록"""
    if "d" not in _daily:
        by, ds = H.all_days()
        _daily["d"] = {d: dict(o=by[d][0][1], h=max(x[2] for x in by[d]), l=min(x[3] for x in by[d]),
                               c=by[d][-1][4], v=sum(x[5] for x in by[d])) for d in ds}
        _daily["ds"] = list(ds)
    return _daily["d"], _daily["ds"]


def prev_days(d, k=1):
    """d 이전 거래일 k 개 (오래된 것부터). 모자라면 있는 만큼"""
    dl, ds = daily()
    i = _idx(ds, d)
    return ds[max(0, i - k):i]


def _idx(ds, d):
    import bisect
    return bisect.bisect_left(ds, d)


def prev_ohlc(d):
    """전일 정규장 일봉 dict(o,h,l,c,v) 또는 None"""
    p = prev_days(d, 1)
    return daily()[0][p[0]] if p else None


def daily_sma(d, n):
    """d 이전 n 일 종가 평균 (그날 미포함). 모자라면 None"""
    p = prev_days(d, n)
    if len(p) < n:
        return None
    dl = daily()[0]
    return sum(dl[x]["c"] for x in p) / n


def daily_atr(d, n=14):
    """d 이전 n 일 일봉 ATR(단순 평균 TR, 가격 단위). 모자라면 None"""
    p = prev_days(d, n + 1)
    if len(p) < n + 1:
        return None
    dl = daily()[0]
    tr = []
    for a, b in zip(p, p[1:]):
        x, pc = dl[b], dl[a]["c"]
        tr.append(max(x["h"] - x["l"], abs(x["h"] - pc), abs(x["l"] - pc)))
    return sum(tr) / n


def daily_return(d, n):
    """d 이전 n 거래일 수익률 (전일 종가 / n+1 일 전 종가 − 1)"""
    p = prev_days(d, n + 1)
    if len(p) < n + 1:
        return None
    dl = daily()[0]
    return dl[p[-1]]["c"] / dl[p[0]]["c"] - 1


def nr_day(d, n=7):
    """전일이 최근 n 일 중 변동폭(고가−저가)이 가장 작은 날이었나 (NR7). 전일이 인사이드 데이였나도 함께.
    반환 (nr, inside)"""
    p = prev_days(d, n)
    if len(p) < n:
        return None, None
    dl = daily()[0]
    rng = [dl[x]["h"] - dl[x]["l"] for x in p]
    nr = rng[-1] == min(rng)
    a, b = dl[p[-2]], dl[p[-1]]
    inside = b["h"] <= a["h"] and b["l"] >= a["l"]
    return nr, inside


# ── 프리마켓 ───────────────────────────────────────────
_ext = {}


def _load_ext():
    if "x" in _ext:
        return _ext["x"]
    path = H.DATA / "SOXL_1m.csv"
    shift = M.detect_shift_csv(path)[0] or 0
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            ts = M.parse_ts(r.get("ts_utc") or r.get("timestamp"))
            if ts is None:
                continue
            t = ts + timedelta(minutes=shift)
            d, mm = M.et_min(t)
            if PRE_START <= mm < M.OPEN_M:
                try:
                    out.setdefault(d, []).append((t, float(r["open"]), float(r["high"]), float(r["low"]),
                                                  float(r["close"]), float(r.get("volume") or 0)))
                except (ValueError, KeyError):
                    pass
    for d in out:
        out[d].sort()
    _ext["x"] = out
    return out


def premarket(d, start_et_min=PRE_START):
    """프리마켓(기본 04:00~09:29 ET) dict(h, l, last, v, n) 또는 None. start_et_min 으로 시작 시각(ET 자정부터 분) 조정"""
    rows = [x for x in _load_ext().get(d, []) if M.et_min(x[0])[1] >= start_et_min]
    if not rows:
        return None
    return dict(h=max(x[2] for x in rows), l=min(x[3] for x in rows), last=rows[-1][4],
                v=sum(x[5] for x in rows), n=len(rows))


# ── 지지·저항 레벨 ─────────────────────────────────────


def opening_range(b1, d, minutes):
    """개장 후 minutes 분 고가·저가 (그 시간이 지나야 아는 값: m >= minutes 부터 사용)"""
    xs = [b for b in bars(b1, d, 1) if 0 <= b["m"] < minutes]
    if not xs:
        return None
    return dict(h=max(b["h"] for b in xs), l=min(b["l"] for b in xs), v=sum(b["v"] for b in xs))


def floor_pivots(h, l, c):
    """고전 플로어 피벗 (전일 고가·저가·종가)"""
    p = (h + l + c) / 3
    return dict(P=p, R1=2 * p - l, S1=2 * p - h, R2=p + (h - l), S2=p - (h - l),
                R3=h + 2 * (p - l), S3=l - 2 * (h - p))


def camarilla(h, l, c):
    """카마릴라 피벗 H1~H4, L1~L4 (전일 고가·저가·종가)"""
    r = h - l
    return dict(H4=c + r * 1.1 / 2, H3=c + r * 1.1 / 4, H2=c + r * 1.1 / 6, H1=c + r * 1.1 / 12,
                L1=c - r * 1.1 / 12, L2=c - r * 1.1 / 6, L3=c - r * 1.1 / 4, L4=c - r * 1.1 / 2)


def volume_profile(b1, step_pct=0.002, va=0.70):
    """1분봉으로 만든 거래량 프로파일: dict(poc, vah, val). 가격 칸 = 대표가(h+l+c)/3 를 step_pct 간격으로.
    전일 프로파일을 쓰려면 by_day[전일] 을 넘긴다."""
    if not b1:
        return None
    ref = b1[0][1]
    step = ref * step_pct
    vol = {}
    for t, o, h, l, c, v in b1:
        k = round(((h + l + c) / 3) / step)
        vol[k] = vol.get(k, 0) + v
    if not vol:
        return None
    ks = sorted(vol)
    poc = max(ks, key=lambda k: vol[k])
    tot, acc = sum(vol.values()), vol[poc]
    lo = hi = ks.index(poc)
    while acc < va * tot and (lo > 0 or hi < len(ks) - 1):
        up = vol[ks[hi + 1]] if hi < len(ks) - 1 else -1
        dn = vol[ks[lo - 1]] if lo > 0 else -1
        if up >= dn:
            hi += 1
            acc += up
        else:
            lo -= 1
            acc += dn
    return dict(poc=poc * step, vah=ks[hi] * step, val=ks[lo] * step)


def swing_points(bs, left=3, right=3):
    """스윙 고점·저점: [(확정된 봉 위치, 'H'|'L', 가격, 스윙 봉 위치)]. 오른쪽 right 봉이 끝나야 확정되므로
    확정 위치 = 스윙 봉 + right. 신호는 확정 위치 이후에만 쓸 것."""
    out = []
    for i in range(left, len(bs) - right):
        hs = [b["h"] for b in bs[i - left:i + right + 1]]
        ls = [b["l"] for b in bs[i - left:i + right + 1]]
        if bs[i]["h"] == max(hs) and hs.count(bs[i]["h"]) == 1:
            out.append((i + right, "H", bs[i]["h"], i))
        if bs[i]["l"] == min(ls) and ls.count(bs[i]["l"]) == 1:
            out.append((i + right, "L", bs[i]["l"], i))
    return out


def round_levels(price, step, k=3):
    """price 근처 step 단위 라운드 넘버 (위아래 k 개씩)"""
    base = math.floor(price / step) * step
    return [base + j * step for j in range(-k + 1, k + 1)]


def near(price, level, tol):
    """price 가 level 의 ±tol(비율) 안인가"""
    return abs(price / level - 1) <= tol


# ── 보조지표 (리스트 입력, 같은 길이 리스트 출력, 계산 못 하는 앞부분은 None) ──


def sma(x, n):
    out, s = [], 0.0
    for i, v in enumerate(x):
        s += v
        if i >= n:
            s -= x[i - n]
        out.append(s / n if i >= n - 1 else None)
    return out


def ema(x, n):
    out, e, k = [], None, 2 / (n + 1)
    for i, v in enumerate(x):
        if i == n - 1:
            e = sum(x[:n]) / n
        elif i >= n:
            e = v * k + e * (1 - k)
        out.append(e)
    return out


def stdev(x, n):
    out = []
    for i in range(len(x)):
        if i < n - 1:
            out.append(None)
            continue
        w = x[i - n + 1:i + 1]
        mu = sum(w) / n
        out.append(math.sqrt(sum((v - mu) ** 2 for v in w) / n))
    return out


def rsi(x, n=14):
    """와일더 RSI"""
    out = [None] * len(x)
    if len(x) <= n:
        return out
    g = [max(x[i] - x[i - 1], 0) for i in range(1, len(x))]
    ls = [max(x[i - 1] - x[i], 0) for i in range(1, len(x))]
    ag, al = sum(g[:n]) / n, sum(ls[:n]) / n
    out[n] = 100 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n + 1, len(x)):
        ag = (ag * (n - 1) + g[i - 1]) / n
        al = (al * (n - 1) + ls[i - 1]) / n
        out[i] = 100 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def macd(x, fast=12, slow=26, sig=9):
    """(macd, signal, hist)"""
    ef, es = ema(x, fast), ema(x, slow)
    m = [a - b if a is not None and b is not None else None for a, b in zip(ef, es)]
    first = next((i for i, v in enumerate(m) if v is not None), None)
    s = [None] * len(x)
    if first is not None:
        e = ema(m[first:], sig)
        s[first:] = e
    h = [a - b if a is not None and b is not None else None for a, b in zip(m, s)]
    return m, s, h


def bbands(x, n=20, k=2.0):
    """(mid, up, lo)"""
    mid, sd = sma(x, n), stdev(x, n)
    up = [m + k * s if m is not None else None for m, s in zip(mid, sd)]
    lo = [m - k * s if m is not None else None for m, s in zip(mid, sd)]
    return mid, up, lo


def true_range(bs):
    out = []
    for i, b in enumerate(bs):
        if i == 0:
            out.append(b["h"] - b["l"])
        else:
            pc = bs[i - 1]["c"]
            out.append(max(b["h"] - b["l"], abs(b["h"] - pc), abs(b["l"] - pc)))
    return out


def atr(bs, n=14):
    """와일더 ATR (봉 dict 목록)"""
    tr = true_range(bs)
    out = [None] * len(bs)
    if len(bs) < n:
        return out
    a = sum(tr[:n]) / n
    out[n - 1] = a
    for i in range(n, len(bs)):
        a = (a * (n - 1) + tr[i]) / n
        out[i] = a
    return out


def keltner(bs, n=20, k=1.5):
    """(mid=EMA(n), up, lo) — ATR(n) 폭"""
    mid, a = ema([b["c"] for b in bs], n), atr(bs, n)
    up = [m + k * v if m is not None and v is not None else None for m, v in zip(mid, a)]
    lo = [m - k * v if m is not None and v is not None else None for m, v in zip(mid, a)]
    return mid, up, lo


def supertrend(bs, n=10, mult=3.0):
    """슈퍼트렌드: (선 가격, 방향 +1/-1) 리스트"""
    a = atr(bs, n)
    line, dirn = [None] * len(bs), [None] * len(bs)
    fu = fl = None
    d = 1
    for i, b in enumerate(bs):
        if a[i] is None:
            continue
        hl2 = (b["h"] + b["l"]) / 2
        bu, bl = hl2 + mult * a[i], hl2 - mult * a[i]
        pc = bs[i - 1]["c"] if i else b["c"]
        fu = bu if fu is None or bu < fu or pc > fu else fu
        fl = bl if fl is None or bl > fl or pc < fl else fl
        if d == 1 and b["c"] < fl:
            d = -1
        elif d == -1 and b["c"] > fu:
            d = 1
        dirn[i] = d
        line[i] = fl if d == 1 else fu
    return line, dirn


def adx(bs, n=14):
    """(adx, +DI, -DI) 와일더"""
    L = len(bs)
    adx_, pdi, mdi = [None] * L, [None] * L, [None] * L
    if L < 2 * n + 1:
        return adx_, pdi, mdi
    tr = true_range(bs)
    pdm, mdm = [0.0], [0.0]
    for i in range(1, L):
        up, dn = bs[i]["h"] - bs[i - 1]["h"], bs[i - 1]["l"] - bs[i]["l"]
        pdm.append(up if up > dn and up > 0 else 0.0)
        mdm.append(dn if dn > up and dn > 0 else 0.0)
    s_tr, s_p, s_m = sum(tr[1:n + 1]), sum(pdm[1:n + 1]), sum(mdm[1:n + 1])
    dx = []
    for i in range(n, L):
        if i > n:
            s_tr = s_tr - s_tr / n + tr[i]
            s_p = s_p - s_p / n + pdm[i]
            s_m = s_m - s_m / n + mdm[i]
        p, m_ = (100 * s_p / s_tr, 100 * s_m / s_tr) if s_tr else (0, 0)
        pdi[i], mdi[i] = p, m_
        dx.append(100 * abs(p - m_) / (p + m_) if p + m_ else 0)
        if len(dx) == n:
            adx_[i] = sum(dx) / n
        elif len(dx) > n:
            adx_[i] = (adx_[i - 1] * (n - 1) + dx[-1]) / n
    return adx_, pdi, mdi


def vwap_bands(bs):
    """그날 봉 목록(개장부터)으로 (vwap, 표준편차) — 거래량 가중 표준편차. 밴드 = vwap ± k*sd"""
    pv = vv = pv2 = 0.0
    vw, sd = [], []
    for b in bs:
        tp = (b["h"] + b["l"] + b["c"]) / 3
        pv += tp * b["v"]
        pv2 += tp * tp * b["v"]
        vv += b["v"]
        if vv > 0:
            m = pv / vv
            vw.append(m)
            sd.append(math.sqrt(max(pv2 / vv - m * m, 0.0)))
        else:
            vw.append(None)
            sd.append(None)
    return vw, sd


def anchored_vwap(b1, t_anchor):
    """t_anchor(UTC) 부터의 1분봉 VWAP: [(t, avwap)]"""
    pv = vv = 0.0
    out = []
    for t, o, h, l, c, v in b1:
        if t < t_anchor:
            continue
        pv += (h + l + c) / 3 * v
        vv += v
        out.append((t, pv / vv if vv else None))
    return out


def rvol_open(by_day, d, minutes=5, n=20):
    """개장 후 minutes 분 거래량 / 직전 n 일 같은 시간대 평균. 모자라면 None"""
    def v(dd):
        xs = bars(by_day[dd], dd, 1)
        return sum(b["v"] for b in xs if 0 <= b["m"] < minutes)
    p = prev_days(d, n)
    if len(p) < n:
        return None
    avg = sum(v(x) for x in p) / n
    return v(d) / avg if avg else None


# ── 매매 시뮬레이터 ───────────────────────────────────


def trade(b1, d, m_in, side, stop=None, sd=None, target=None, tp=None, tp_R=None, hold=120,
          exit_fn=None, cost=H.COST, smin=0.005, smax=0.04, tag=""):
    """정규장 m_in 분 1분봉 시가에 진입하는 매매 하나. 반환 dict(date,R,side,why,m,sd,t_in,t_out,tag,e,x) 또는 None.
      손절: stop(가격) 또는 sd(비율) 중 하나 — 필수. 손절폭이 smax 넘으면 매매 안 함, smin 아래면 smin 으로.
      익절: target(가격) · tp(비율) · tp_R(손절폭 배수) 중 하나, 또는 없음(시간·exit_fn 청산만).
      hold: 최대 보유 분. 15:55 ET 에 강제 청산.
      exit_fn(k, x): 진입 뒤 k 번째 1분봉 x=(t,o,h,l,c,v) 가 끝났을 때 True 면 그 봉 종가에 청산 (지표 청산용).
         exit_fn 은 그 봉까지의 정보만 써야 한다."""
    if m_in < 0 or m_in > LAST_ENTRY_M:
        return None
    t_in = t_utc(d, m_in)
    after = [x for x in b1 if x[0] >= t_in]
    if not after or (after[0][0] - t_in) >= timedelta(minutes=2):
        return None
    e = after[0][1]
    if stop is not None:
        sd = side * (e - stop) / e
    if sd is None or sd <= 0 or sd > smax:
        return None
    sd = max(sd, smin)
    stp = e * (1 - side * sd)
    if target is not None:
        tgt = target
        if side * (tgt - e) <= 0:
            return None
    elif tp is not None:
        tgt = e * (1 + side * tp)
    elif tp_R is not None:
        tgt = e * (1 + side * tp_R * sd)
    else:
        tgt = None
    t_end = min(t_in + timedelta(minutes=hold), t_utc(d, EOD_M))
    last = None
    for k, x in enumerate(after):
        t, o, h, l, c, v = x
        if t >= t_end:
            break
        last = x
        if (l <= stp) if side > 0 else (h >= stp):
            px = min(o, stp) if side > 0 else max(o, stp)   # 갭으로 손절선을 넘어 열리면 시가에 체결
            return _res(d, side, e, px, sd, cost, m_in, t_in, t, "손절", tag)
        if tgt is not None and ((h >= tgt) if side > 0 else (l <= tgt)):
            return _res(d, side, e, tgt, sd, cost, m_in, t_in, t, "익절", tag)
        if exit_fn is not None and exit_fn(k, x):
            return _res(d, side, e, c, sd, cost, m_in, t_in, t, "지표 청산", tag)
    if last is None:
        return None
    return _res(d, side, e, last[4], sd, cost, m_in, t_in, last[0], "시간 청산", tag)


def _res(d, side, e, px, sd, cost, m_in, t_in, t_out, why, tag):
    R = (side * (px / e - 1) - cost) / sd
    return dict(date=d, R=R, side=side, why=why, m=m_in, sd=sd, t_in=t_in, t_out=t_out, tag=tag, e=e, x=px)


def one_account(trades):
    """같은 계좌·포지션 하나: 겹치는 매매는 먼저 진입한 것만 (H.combine 과 같음)"""
    return H.combine(trades)
