# -*- coding: utf-8 -*-
"""
research/eye/eye_lib.py — 운영자 '눈'을 수치로 쪼개는 부품 모음 (2026-10-15)
==============================================================================
모든 함수는 **i 번째 5분봉이 막 완성된 시점**에서 계산한다.
  · 쓰는 데이터: 오늘 b5[:i+1], 그 이전 날짜의 봉(전일 고·저·종, 전일 5분봉)뿐  → 미래 정보 없음
  · side: +1 롱 / -1 숏. '유리한 방향'으로 부호를 맞춘 값은 이름에 s_ 를 붙인다.

feats(...) 하나를 부르면 아래 이름표의 값이 dict 로 나온다. 이름표의 뜻은 research/eye/EYE_FEATURES.md.
가설 파일은 이 값들로 조건을 만들고, Funnel 로 "조건마다 몇 개가 떨어졌나"를 남긴다 (card.py 가 기록).
"""
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

RES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402

M = H.M


# ── 아룬·칼만 (soxl_monitor.py 2026-10-08 판과 같은 계산 — 저장소의 옛 모니터 파일에 없어서 여기 둔다) ──
def aroon_val(h, l, i, n):
    if i < n:
        return None
    wh, wl = h[i - n:i + 1], l[i - n:i + 1]
    mh, ml = max(wh), min(wl)
    since_h = n - max(k for k, v in enumerate(wh) if v == mh)
    since_l = n - max(k for k, v in enumerate(wl) if v == ml)
    return 100.0 * (n - since_h) / n, 100.0 * (n - since_l) / n


def kalman_line(close, q=0.0003 ** 2, r=0.0010 ** 2):
    lv, sl = [], []
    if not close:
        return lv, sl
    x0, x1 = math.log(close[0]), 0.0
    p00, p01, p11 = 1e-2, 0.0, 1e-2
    for i, cl in enumerate(close):
        z = math.log(cl)
        if i > 0:
            x0, x1 = x0 + x1, x1
            p00, p01, p11 = (p00 + 2 * p01 + p11 + q * 0.25, p01 + p11 + q * 0.5, p11 + q)
        S = p00 + r
        k0, k1 = p00 / S, p01 / S
        y = z - x0
        x0, x1 = x0 + k0 * y, x1 + k1 * y
        p00, p01, p11 = (1 - k0) * p00, (1 - k0) * p01, p11 - k1 * p01
        lv.append(math.exp(x0))
        sl.append(x1)
    return lv, sl


# ── 기본 계산 ──────────────────────────────────────────
def prev_day(days_all, d):
    k = days_all.index(d) if d in days_all else None
    return days_all[k - 1] if k else None


def day_hlc(b1):
    """정규장 1분봉 → (고, 저, 종)"""
    return max(b[2] for b in b1), min(b[3] for b in b1), b1[-1][4]


def pivots(ph, pl, pc):
    """관문(피봇 저항 1~3) · 끝판왕(저항 4) · 지지 1~3 — kiwoom-chart-lines 와 같은 식"""
    P = (ph + pl + pc) / 3
    rng = ph - pl
    return dict(P=P, R1=2 * P - pl, R2=P + rng, R3=P + 2 * rng, R4=P + 3 * rng,
                S1=2 * P - ph, S2=P - rng, S3=P - 2 * rng)


def ema(xs, n):
    a, out = 2 / (n + 1), []
    for x in xs:
        out.append(x if not out else a * x + (1 - a) * out[-1])
    return out


def rsi(c, n=14):
    if len(c) <= n:
        return float("nan")
    g = l = 0.0
    for k in range(1, n + 1):
        dlt = c[k] - c[k - 1]
        g += max(dlt, 0); l += max(-dlt, 0)
    g /= n; l /= n
    for k in range(n + 1, len(c)):
        dlt = c[k] - c[k - 1]
        g = (g * (n - 1) + max(dlt, 0)) / n
        l = (l * (n - 1) + max(-dlt, 0)) / n
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def atr_pct(seq, n=14):
    if len(seq) <= n:
        return float("nan")
    tr = [max(b["h"] - b["l"], abs(b["h"] - a["c"]), abs(b["l"] - a["c"])) for a, b in zip(seq[:-1], seq[1:])]
    return sum(tr[-n:]) / n / seq[-1]["c"]


def candle(b):
    rg = b["h"] - b["l"]
    if rg <= 0:
        return dict(body=0.0, upw=0.0, low=0.0, rng=0.0, bodyr=0.0)
    return dict(body=(b["c"] - b["o"]) / b["o"], rng=rg / b["o"], bodyr=abs(b["c"] - b["o"]) / rg,
                upw=(b["h"] - max(b["o"], b["c"])) / rg, low=(min(b["o"], b["c"]) - b["l"]) / rg)


def swing_points(b5, i, k=2):
    """i 까지 확정된 스윙 저점·고점(양옆 k봉보다 낮/높은 봉). 확정은 k봉 뒤에야 되므로 j <= i-k 만."""
    lows, highs = [], []
    for j in range(k, i - k + 1):
        w = b5[j - k:j + k + 1]
        if b5[j]["l"] == min(x["l"] for x in w):
            lows.append(j)
        if b5[j]["h"] == max(x["h"] for x in w):
            highs.append(j)
    return lows, highs


def double_touch(b5, i, side, tol=0.006, min_gap=3, look=24):
    """쌍바닥(롱)/쌍봉(숏): 최근 look 봉 안에서 확정된 스윙 두 개의 가격 차가 tol 이내, min_gap 봉 이상 떨어짐.
    반환: dict(diff=두 점 차이%, gap=봉 간격, bounce=사이 반등폭%, age=두 번째 점 이후 봉 수, level=두 점 중 극값, neck=사이 고점/저점)
    없으면 None"""
    lows, highs = swing_points(b5, i)
    pts = [j for j in (lows if side > 0 else highs) if j >= i - look]
    best = None
    for a in range(len(pts)):
        for b in range(a + 1, len(pts)):
            j1, j2 = pts[a], pts[b]
            if j2 - j1 < min_gap:
                continue
            p1 = b5[j1]["l"] if side > 0 else b5[j1]["h"]
            p2 = b5[j2]["l"] if side > 0 else b5[j2]["h"]
            diff = abs(p2 / p1 - 1)
            if diff > tol:
                continue
            mid = b5[j1:j2 + 1]
            neck = max(x["h"] for x in mid) if side > 0 else min(x["l"] for x in mid)
            bounce = (neck / min(p1, p2) - 1) if side > 0 else (1 - neck / max(p1, p2))
            cand = dict(diff=diff, gap=j2 - j1, bounce=bounce, age=i - j2,
                        level=min(p1, p2) if side > 0 else max(p1, p2), neck=neck)
            if best is None or cand["age"] < best["age"]:
                best = cand
    return best


# ── 하루 준비물 (전일 값 등) ───────────────────────────
class DayCtx:
    """그날 신호 계산에 필요한 과거 값. 오늘 데이터는 b5[:i+1] 로 따로 받는다."""

    def __init__(self, by_day, days_all, d, extra=None):
        self.d = d
        self.b1 = by_day[d]
        self.b5 = M.rth_5m(self.b1, d)
        self.vw = M.vwap_series(self.b5)
        pdte = prev_day(days_all, d)
        self.prev = None
        self.hist5 = []
        if pdte is not None and pdte in by_day:
            ph, pl, pc = day_hlc(by_day[pdte])
            self.prev = dict(h=ph, l=pl, c=pc, **pivots(ph, pl, pc))
            self.hist5 = M.rth_5m(by_day[pdte], pdte)
        self.kl, self.ks = kalman_line([x["c"] for x in self.b5])
        self.extra = extra or {}          # {"QQQ": b5_list, "MU": b5_list, "SOXX": b5_list} (있을 때만)

    def t_entry(self, i):
        d = self.d
        return (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + self.b5[i]["m"] + 5)).astimezone(M.UTC)


# ── 부품 값 한 번에 ───────────────────────────────────
def feats(ctx, i, side):
    b5, vw = ctx.b5, ctx.vw
    b = b5[i]
    o0 = b5[0]["o"]
    c = b["c"]
    seq = ctx.hist5 + b5[:i + 1]
    closes = [x["c"] for x in seq]
    cd = candle(b)
    f = {}
    # 시간
    f["t_min"] = b["m"] + 5                                   # 개장 후 분 (이 봉이 끝난 시각)
    # 추세·위치
    f["open_move"] = c / o0 - 1
    f["s_open_move"] = side * f["open_move"]
    f["s_ext_move"] = (max(x["h"] for x in b5[:i + 1]) / o0 - 1) if side > 0 else (1 - min(x["l"] for x in b5[:i + 1]) / o0)
    if ctx.prev:
        f["pc_move"] = c / ctx.prev["c"] - 1
        f["gap"] = o0 / ctx.prev["c"] - 1
    f["vwap_dist"] = c / vw[i] - 1 if vw[i] == vw[i] else float("nan")
    f["s_vwap_dist"] = side * f["vwap_dist"]
    n = 0
    for k in range(i, -1, -1):
        if (b5[k]["c"] - vw[k]) * side > 0:
            n += 1
        else:
            break
    f["s_vwap_run"] = n                                        # 유리한 쪽으로 VWAP 위/아래 연속 봉 수
    # 같은 색 연속 (원웨이)
    run, bodies = 0, []
    for k in range(i, -1, -1):
        if (b5[k]["c"] - b5[k]["o"]) * side > 0:
            run += 1; bodies.append(abs(b5[k]["c"] / b5[k]["o"] - 1))
        else:
            break
    f["s_color_run"] = run
    f["s_color_run_body"] = sum(bodies) / len(bodies) if bodies else 0.0
    last6 = b5[max(0, i - 5):i + 1]
    f["s_color_6"] = sum(1 for x in last6 if (x["c"] - x["o"]) * side > 0)   # 최근 6봉 중 유리한 색 수
    f["body_avg6"] = sum(abs(x["c"] / x["o"] - 1) for x in last6) / len(last6)
    # 캔들 모양 (이 봉)
    f["body"] = cd["body"]; f["s_body"] = side * cd["body"]; f["rng"] = cd["rng"]; f["bodyr"] = cd["bodyr"]
    f["upw"] = cd["upw"]; f["loww"] = cd["low"]
    f["s_rej_wick"] = cd["low"] if side > 0 else cd["upw"]   # 진입 방향 '받쳐 주는' 꼬리 (롱=아랫꼬리)
    f["s_bad_wick"] = cd["upw"] if side > 0 else cd["low"]   # 진입 방향 '눌러 주는' 꼬리 (롱=윗꼬리)
    f["s_rej_wick_pct"] = ((min(b["o"], c) - b["l"]) if side > 0 else (b["h"] - max(b["o"], c))) / c   # 받침 꼬리 길이 (가격 대비 %)
    f["s_bad_wick_pct"] = ((b["h"] - max(b["o"], c)) if side > 0 else (min(b["o"], c) - b["l"])) / c
    # 직전 N봉 범위 돌파 (잡음 구간 끝 → 방향 확인)
    for nn in (6, 12):
        if i >= nn:
            prev_n = b5[i - nn:i]
            hh, ll = max(x["h"] for x in prev_n), min(x["l"] for x in prev_n)
            f[f"s_break{nn}"] = (c / hh - 1) if side > 0 else (1 - c / ll)      # +면 직전 N봉 고(저)점을 종가로 넘음
            f[f"box{nn}"] = hh / ll - 1                                          # 직전 N봉 폭 (좁을수록 잡음·횡보)
    if i >= 1:
        pc_ = candle(b5[i - 1])
        f["prev_s_body"] = side * pc_["body"]
        f["prev_s_rej_wick"] = pc_["low"] if side > 0 else pc_["upw"]
    # 거래량
    v = b["v"]
    p6 = [x["v"] for x in b5[max(0, i - 6):i]]
    f["vol6"] = v / (sum(p6) / len(p6)) if p6 and sum(p6) > 0 else float("nan")
    pd_ = [x["v"] for x in b5[:i]]
    f["vol_day"] = v / (sum(pd_) / len(pd_)) if pd_ and sum(pd_) > 0 else float("nan")
    # 극값
    hi_sofar, lo_sofar = max(x["h"] for x in b5[:i + 1]), min(x["l"] for x in b5[:i + 1])
    f["is_day_high"] = int(b["h"] >= hi_sofar); f["is_day_low"] = int(b["l"] <= lo_sofar)
    f["from_low"] = c / lo_sofar - 1; f["from_high"] = 1 - c / hi_sofar
    f["day_range"] = hi_sofar / lo_sofar - 1
    f["pos_in_range"] = (c - lo_sofar) / (hi_sofar - lo_sofar) if hi_sofar > lo_sofar else 0.5
    # 쌍바닥 / 쌍봉 (진입 방향 기준: 롱=쌍바닥, 숏=쌍봉)
    dt = double_touch(b5, i, side)
    f["dbl"] = int(dt is not None)
    if dt:
        f["dbl_diff"], f["dbl_gap"], f["dbl_bounce"], f["dbl_age"] = dt["diff"], dt["gap"], dt["bounce"], dt["age"]
        f["dbl_neck_break"] = int((c - dt["neck"]) * side > 0)
        f["dbl_level"] = dt["level"]
    # 되돌림 (직전 스윙 기준)
    lows, highs = swing_points(b5, i)
    if lows and highs:
        jl, jh = lows[-1], highs[-1]
        lo, hi = b5[jl]["l"], b5[jh]["h"]
        if hi > lo:
            # 마지막 다리 방향: 고점이 나중이면 상승 다리 → 지금 얼마나 되돌렸나
            f["retrace"] = (hi - c) / (hi - lo) if jh > jl else (c - lo) / (hi - lo)
            f["leg_up"] = int(jh > jl)
    # 관문 · 끝판왕 · 지지 (전일 기준)
    if ctx.prev:
        lv = {k: ctx.prev[k] for k in ("R1", "R2", "R3", "R4", "S1", "S2", "S3", "P")}
        above = [(p / c - 1, k) for k, p in lv.items() if p > c]
        below = [(1 - p / c, k) for k, p in lv.items() if p <= c]
        if above:
            f["piv_up_dist"], f["piv_up_name"] = min(above)
        if below:
            f["piv_dn_dist"], f["piv_dn_name"] = min(below)
        f["s_room"] = f.get("piv_up_dist", float("nan")) if side > 0 else f.get("piv_dn_dist", float("nan"))   # 진입 방향 앞의 첫 선까지 여유
        f["s_wall"] = f.get("piv_dn_dist", float("nan")) if side > 0 else f.get("piv_up_dist", float("nan"))   # 뒤에 받쳐 주는 선까지
        # 피보 선 (태초마을 50 · 61.8 · 76.4) — 고=max(오늘 지금까지 고, 전일 고)
        H_, L_ = max(hi_sofar, ctx.prev["h"]), min(lo_sofar, ctx.prev["l"])
        if H_ > L_:
            f["fib_pos"] = (c - L_) / (H_ - L_)
            f["fib_near"] = min(abs(f["fib_pos"] - x) for x in (0.236, 0.382, 0.5, 0.618, 0.764))
    # 지표
    f["rsi14"] = rsi(closes, 14)
    f["atr14"] = atr_pct(seq, 14)
    em9, em21 = ema(closes, 9), ema(closes, 21)
    f["s_ema_gap"] = side * (em9[-1] / em21[-1] - 1)
    f["s_ema9_slope"] = side * (em9[-1] / em9[-4] - 1) if len(em9) > 4 else float("nan")
    k = len(seq) - 1
    av = aroon_val([x["h"] for x in seq], [x["l"] for x in seq], k, 25)
    if av:
        f["s_aroon"] = (av[0] - av[1]) * side                 # +면 진입 방향 아룬 우세
    f["s_kal_slope"] = side * ctx.ks[i] * 1e4
    f["s_kal_dist"] = side * (c / ctx.kl[i] - 1)
    # 다른 종목 (있을 때만, 같은 시각 5분봉)
    for name, xb in ctx.extra.items():
        if xb and len(xb) > i:
            f[f"{name}_move"] = xb[i]["c"] / xb[0]["o"] - 1
            f[f"s_{name}_vs"] = side * (f["open_move"] - f[f"{name}_move"])   # SOXL 이 그 종목보다 얼마나 더 갔나
    return f


def exit_feats(ctx, i, side, entry, i_entry):
    """보유 중 i 번째 봉 완성 시점의 청산 판단용 값 (꼭대기 신호 등)"""
    b5 = ctx.b5
    b = b5[i]
    cd = candle(b)
    seg = b5[i_entry:i + 1]
    f = {}
    f["gain"] = side * (b["c"] / entry - 1)
    f["mfe"] = (max(x["h"] for x in seg) / entry - 1) if side > 0 else (1 - min(x["l"] for x in seg) / entry)
    f["giveback"] = f["mfe"] - f["gain"]
    f["bars_held"] = i - i_entry + 1
    f["is_ext"] = int(b["h"] >= max(x["h"] for x in seg)) if side > 0 else int(b["l"] <= min(x["l"] for x in seg))
    f["rev_wick"] = cd["upw"] if side > 0 else cd["low"]      # 진행 방향 반대 꼬리 (꼭대기 신호의 꼬리)
    p6 = [x["v"] for x in b5[max(0, i - 6):i]]
    f["vol6"] = b["v"] / (sum(p6) / len(p6)) if p6 and sum(p6) > 0 else float("nan")
    f["s_body"] = side * cd["body"]
    return f


# ── 깔때기 (조건마다 몇 개가 떨어졌나) ─────────────────
class Funnel:
    """가설 코드에서 후보 하나마다:
         fn.start(날짜, 분, 방향, 가격)
         fn.check("조건 이름", 통과여부, 값, 문턱)   ← 조건을 **전부** 부른다 (중간에 멈추지 않음)
         passed = fn.finish()
    기록되는 것
      · 깔때기: 조건 순서대로 '여기서 처음 떨어진' 후보 수
      · 단독 탈락: 다른 조건은 다 맞고 이 조건 하나 때문에만 떨어진 후보 (값·문턱 포함) → 카드의 '아깝게 탈락' 표
    """

    def __init__(self):
        self.order, self.first_fail, self.solo = [], {}, {}
        self.n_cand = self.n_pass = 0
        self._cur = None

    def start(self, d, m, side, price):
        self._cur = dict(date=str(d), m=m, side=side, price=price, res=[])

    def check(self, name, ok, val=None, thr=None):
        if name not in self.first_fail:
            self.order.append(name)
            self.first_fail[name] = 0
            self.solo[name] = []
        self._cur["res"].append((name, bool(ok), val, thr))
        return ok

    def finish(self):
        cur, self._cur = self._cur, None
        self.n_cand += 1
        bad = [r for r in cur["res"] if not r[1]]
        if not bad:
            self.n_pass += 1
            return True
        self.first_fail[bad[0][0]] += 1
        if len(bad) == 1:
            name, _, val, thr = bad[0]
            self.solo[name].append(dict(date=cur["date"], m=cur["m"], side=cur["side"], price=cur["price"], val=val, thr=thr))
        return False

    def summary(self):
        return dict(order=self.order, first_fail=self.first_fail, n_cand=self.n_cand, n_pass=self.n_pass,
                    solo={k: v for k, v in self.solo.items()})


# ── 손절가 고르기 ──────────────────────────────────────
def stop_price(ctx, i, side, mode, buf=0.0, k=1.0):
    """mode: 'bar' 신호 봉 저/고 · 'day' 당일 지금까지 저/고 · 'swing' 직전 확정 스윙 저/고 ·
    'dbl' 쌍바닥/쌍봉 극값(없으면 None) · 'atr' 종가 ∓ k·ATR14 · 'pct' 종가 ∓ k(소수)
    buf: 그 가격에서 더 벌리는 여유(소수, 예 0.001 = 0.1%)"""
    b5, b = ctx.b5, ctx.b5[i]
    c = b["c"]
    if mode == "bar":
        p = b["l"] if side > 0 else b["h"]
    elif mode == "day":
        p = min(x["l"] for x in b5[:i + 1]) if side > 0 else max(x["h"] for x in b5[:i + 1])
    elif mode == "swing":
        lows, highs = swing_points(b5, i)
        pts = lows if side > 0 else highs
        if not pts:
            return None
        p = b5[pts[-1]]["l"] if side > 0 else b5[pts[-1]]["h"]
    elif mode == "dbl":
        dt = double_touch(b5, i, side)
        if not dt:
            return None
        p = dt["level"]
    elif mode == "atr":
        a = atr_pct(ctx.hist5 + b5[:i + 1])
        if a != a:
            return None
        p = c * (1 - side * k * a)
    elif mode == "pct":
        p = c * (1 - side * k)
    else:
        raise ValueError(mode)
    return p * (1 - side * buf)


# ── 매매 따라가기 (손절 1분봉 · 청산 신호 5분봉) ─────────
def track_eye(ctx, i, side, stop, tp=None, hold=120, top_exit=None, cost=H.COST, close_m=385):
    """i 번째 5분봉 완성 직후(다음 1분봉 시가) 진입.
    stop: 손절 가격 · tp: 익절 비율(None=없음) · hold: 최대 보유(분)
    top_exit: None 또는 dict(min_gain=0.01, wick=0.45, vol=1.3, confirm=True) — 꼭대기 신호로 청산
              (보유 중 이익 ≥ min_gain, 진입 후 극값 봉, 반대 꼬리 ≥ wick, 거래량 ≥ vol×직전6봉 →
               confirm 이면 다음 봉이 반대색·극값 못 넘음 확인 뒤, 아니면 바로 다음 1분봉 시가 청산)
    close_m: 개장 후 이 분이 되면 강제 청산(385 = 15:55 ET)
    반환 dict(R, e, x, why, sd, t_exit) 또는 None(진입 불가)"""
    b1, b5 = ctx.b1, ctx.b5
    t0 = ctx.t_entry(i)
    after = [b for b in b1 if b[0] >= t0]
    if not after or (after[0][0] - t0) >= timedelta(minutes=2):
        return None
    e = after[0][1]
    sd = (e - stop) / e if side > 0 else (stop - e) / e
    if sd <= 0:
        return None
    tgt = e * (1 + side * tp) if tp else None
    t_end = t0 + timedelta(minutes=hold)
    t_cls = (datetime(ctx.d.year, ctx.d.month, ctx.d.day, tzinfo=M.ET) + timedelta(minutes=M.OPEN_M + close_m)).astimezone(M.UTC)
    t_end = min(t_end, t_cls)
    # 5분봉 청산 신호 → 그 시각 이후 첫 1분봉 시가에 청산
    exit_at = None
    if top_exit:
        cand = None
        for j in range(i + 1, len(b5)):
            tj = ctx.t_entry(j)               # j 봉이 끝난 시각
            if tj >= t_end:
                break
            g = exit_feats(ctx, j, side, e, i + 1)
            if cand is not None and top_exit.get("confirm", True):
                nb, cb = b5[j], b5[cand]
                ok = ((nb["c"] < nb["o"] and nb["h"] <= cb["h"]) if side > 0 else (nb["c"] > nb["o"] and nb["l"] >= cb["l"]))
                if ok:
                    exit_at = tj; break
                cand = None
            if (g["gain"] >= top_exit.get("min_gain", 0.01) and g["is_ext"] and g["rev_wick"] >= top_exit.get("wick", 0.45)
                    and g["vol6"] == g["vol6"] and g["vol6"] >= top_exit.get("vol", 1.3)):
                if top_exit.get("confirm", True):
                    cand = j
                else:
                    exit_at = tj; break
    last = None
    for t, o, h, l, c, v in after:
        if t >= t_end or (exit_at is not None and t >= exit_at):
            px = o if (exit_at is not None and t >= exit_at and t < t_end) else (last[1] if last else e)
            why = "꼭대기 청산" if (exit_at is not None and t >= exit_at and t < t_end) else "시간 청산"
            tx = t if why == "꼭대기 청산" else (last[0] if last else t)
            return dict(R=(side * (px / e - 1) - cost) / sd, e=e, x=px, why=why, sd=sd, t_exit=tx)
        last = (t, c)
        if (l <= stop) if side > 0 else (h >= stop):
            return dict(R=(-sd - cost) / sd, e=e, x=stop, why="손절", sd=sd, t_exit=t)
        if tgt is not None and ((h >= tgt) if side > 0 else (l <= tgt)):
            return dict(R=(tp - cost) / sd, e=e, x=tgt, why="익절", sd=sd, t_exit=t)
    if last:
        return dict(R=(side * (last[1] / e - 1) - cost) / sd, e=e, x=last[1], why="장 끝", sd=sd, t_exit=last[0])
    return None
