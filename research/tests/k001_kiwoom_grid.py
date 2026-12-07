# -*- coding: utf-8 -*-
"""
k001_kiwoom_grid — 사용자가 키움 HTS 에서 쓰던 지표·신호를 조합해 한 번에 시험 (설정 세션 2026-10-04)

[결과 보기 전에 고정한 것]  ← 잠근 뒤엔 이 파일을 고치지 않는다. 판정은 한 번만.
사용자 결정 (2026-10-04): 차트는 1분봉을 봤고, 앞으로 1분봉·5분봉으로 접근, **매수 판단은 5분봉 기준**.
  답이 없던 항목은 추천값: 롱·숏 둘 다(신호를 거꾸로 뒤집어 숏), 엄격한 기준, MACD 는 표준 12·26·9.

1) 사용자 지표 (키움 수식 그대로 옮김)
  절대값      고 = max(오늘 고가, 전일 고가), 저 = min(오늘 저가, 전일 저가)  (오늘 고저는 '그때까지' 값)
              관문 76.4% = (고×76.4 + 저×23.6)/100 · 바닥 61.8% · 태초마을 50%.  숏 쪽 거울값 23.6% · 38.2%.
  절대값half  (오늘 고가 + 오늘 저가)/2 (그때까지)
  시체소굴    P = (전일 H+L+C)/3 · 저항1 = 2P−L · 저항2 = P+H−L · 저항3 = P+2H−2L · 저항4(끝판왕) = P+3H−3L
  이평 벽     1분봉 이평 N(20·33·60·112·224)이 10봉 연속 오르다 꺾인 순간의 직전 이평값 (valuewhen 가장 최근)
  DEMA 5, 매집봉(거래량 ≥ 20평균×1.6 · ≥ 직전×1.6 · 종가 20이평 상향돌파), 거래량 급증(5평균×1.5 · 직전×1.5),
  CCI(20) 0 돌파, DI+·DI−(14) 교차, RSI(14) 60 돌파, Williams %R(7) −80 돌파, 파라볼릭(0.02·0.2) 돌파,
  스토캐스틱 슬로우 12·7·7 / 20·5·3 (%K 가 %D 를 20 아래에서 상향 교차), MACD 오실레이터(12·26·9) 0 돌파.
  숏은 모두 거울(하향 돌파 · RSI 40 · %R −20 · 스토캐스틱 80 위 하향 교차 · 거래량 신호는 음봉).

2) 조합 A — 신호 × 레벨 위치 × 추세 필터 × 청산  (10 × 7 × 2 × 2 = 280개)
  신호(5분봉 마감): MAJIP · VOL · CCI · DMI · RSI · WR · SAR · STO12 · STO20 · MACD
  레벨 위치(신호 봉 종가 기준, 롱/숏 거울): 없음 · 태초마을 위 · 바닥 61.8 위 · 관문 76.4 위 · 피봇 P 위 · half 위 ·
           '여유'(위쪽 가장 가까운 사용자 레벨까지 ≥ 1%: 관문·바닥·태초마을·저항1~4·이평 벽·전일 고가)
  추세 필터: 없음 · 5분봉 20이평 상승(숏은 하락)
  청산: X1 = 손절 신호 봉 반대 끝 ±0.1%, 익절 2R, 최대 120분 / X2 = 손절 1.5%, 익절 3%, 최대 120분 (② 비슷)
3) 조합 B — 사용자 레벨 × 반응 방식 (14 × 4 = 56개, 청산 X1)
  레벨: 관문 76.4 · 바닥 61.8 · 태초마을 50 · half · P · 저항1·2·3·4 · 벽 20·33·60·112·224
  반응: 돌파 추종(5분 종가가 레벨을 넘어 마감) · 되돌림(돌파 뒤 레벨 ±0.2% 로 돌아와 같은 쪽 마감) ·
        반등/거부(레벨에 닿고 레벨 이쪽에서 같은 방향 봉 마감, 직전 종가도 이쪽) · 가짜 돌파(레벨을 0.2% 넘었다가 반대쪽 마감 → 반대 진입)
공통: 신호 볼 시간 09:40~15:00 ET (5분봉 시작 m 10~330), 진입은 다음 5분봉 시작, 하루 최대 2회, 포지션 하나, 15:55 청산, 비용 0.15%.

4) 판정 (엄격, 사용자 추천안) — 조합 336개
  통과 = ① full 매매 ≥ 75 · ② full 합계 > ② 기준선(+25.9R) · ③ 비용 0.30% 에도 full 평균 > 0 · ④ full 최대 낙폭 ≥ −8R
         · ⑤ 과거 1년(old) 합계 > 0 · ⑥ 2년 합친 t ≥ 3.62 (본페로니: 0.05/336 한쪽)
  준통과 = ①~⑤ 만족, ⑥ 미달 → '전진 시험 자격'은 있지만 우연일 가능성이 크다고 표시.
  전진 시험(forward.py 와 같은 기준)은 통과 > 준통과 순, 그 안에서 2년 합계 최대 하나만.
"""
import json
import math
import statistics as st
import sys
from datetime import date
from pathlib import Path

RES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RES))
import harness as H  # noqa: E402
import lib_ta as T   # noqa: E402

M = H.M
WIN_A, WIN_B, MAX_PER_DAY = 10, 330, 2
N_COMBOS = 336
T_BONF = 3.62
H.PERIODS["old"] = (date(2024, 10, 1), date(2025, 9, 19))

SIGNALS = ["MAJIP", "VOL", "CCI", "DMI", "RSI", "WR", "SAR", "STO12", "STO20", "MACD"]
CONTEXTS = ["NONE", "TAECHO", "BADAK", "GWANMUN", "PIVOT", "HALF", "ROOM"]
FILTERS = ["NONE", "MA20SLOPE"]
EXITS = ["X1", "X2"]
LEVELS = ["GWANMUN", "BADAK", "TAECHO", "HALF", "P", "R1", "R2", "R3", "R4", "W20", "W33", "W60", "W112", "W224"]
REACTS = ["BREAK", "RETEST", "BOUNCE", "FAIL"]


# ── 지표 (키움 정의) ───────────────────────────────────
def cross_up(a, b, i):
    return None not in (a[i], b[i], a[i - 1], b[i - 1]) and a[i - 1] <= b[i - 1] and a[i] > b[i]


def cross_dn(a, b, i):
    return None not in (a[i], b[i], a[i - 1], b[i - 1]) and a[i - 1] >= b[i - 1] and a[i] < b[i]


def cci(bs, n=20):
    tp = [(b["h"] + b["l"] + b["c"]) / 3 for b in bs]
    out = [None] * len(bs)
    for i in range(n - 1, len(bs)):
        w = tp[i - n + 1:i + 1]
        m = sum(w) / n
        md = sum(abs(x - m) for x in w) / n
        out[i] = (tp[i] - m) / (0.015 * md) if md else 0.0
    return out


def willr(bs, n=7):
    out = [None] * len(bs)
    for i in range(n - 1, len(bs)):
        hh = max(b["h"] for b in bs[i - n + 1:i + 1])
        ll = min(b["l"] for b in bs[i - n + 1:i + 1])
        out[i] = (hh - bs[i]["c"]) / (hh - ll) * -100 if hh > ll else -50.0
    return out


def stoch_slow(bs, n, k, d):
    fk = [None] * len(bs)
    for i in range(n - 1, len(bs)):
        hh = max(b["h"] for b in bs[i - n + 1:i + 1])
        ll = min(b["l"] for b in bs[i - n + 1:i + 1])
        fk[i] = (bs[i]["c"] - ll) / (hh - ll) * 100 if hh > ll else 50.0
    sk = _sma_none(fk, k)
    sd = _sma_none(sk, d)
    return sk, sd


def _sma_none(x, n):
    out = [None] * len(x)
    for i in range(len(x)):
        w = x[max(0, i - n + 1):i + 1]
        if len(w) == n and None not in w:
            out[i] = sum(w) / n
    return out


def sar(bs, af0=0.02, afmax=0.2):
    out = [None] * len(bs)
    if len(bs) < 2:
        return out
    up = bs[1]["c"] >= bs[0]["c"]
    ep = bs[0]["h"] if up else bs[0]["l"]
    s = bs[0]["l"] if up else bs[0]["h"]
    af = af0
    for i in range(1, len(bs)):
        b = bs[i]
        s = s + af * (ep - s)
        if up:
            s = min(s, bs[i - 1]["l"], bs[i - 2]["l"] if i >= 2 else bs[i - 1]["l"])
            if b["l"] < s:
                up, s, ep, af = False, ep, b["l"], af0
            elif b["h"] > ep:
                ep, af = b["h"], min(af + af0, afmax)
        else:
            s = max(s, bs[i - 1]["h"], bs[i - 2]["h"] if i >= 2 else bs[i - 1]["h"])
            if b["h"] > s:
                up, s, ep, af = True, ep, b["h"], af0
            elif b["l"] < ep:
                ep, af = b["l"], min(af + af0, afmax)
        out[i] = s
    return out


def walls(closes, n):
    """키움 '벽': 이평 n 이 10봉 연속 상승(직전 봉 기준) 뒤 하락 전환한 순간의 직전 이평값, 가장 최근 것 (각 위치별)"""
    ma = T.sma(closes, n)
    out = [None] * len(closes)
    cur = None
    for i in range(len(closes)):
        if i >= 12 and None not in ma[i - 12:i + 1]:
            up_prev10 = all(ma[j] > ma[j - 1] for j in range(i - 10, i))      # 연속상승(1): 직전 봉까지 10개
            turn = ma[i] < ma[i - 1] and ma[i - 1] > ma[i - 2]
            if up_prev10 and turn:
                cur = ma[i - 1]
        out[i] = cur
    return out


# ── 하루 준비 ──────────────────────────────────────────
def prep_day(by, ds, d):
    bs5, i0 = T.bars_hist(by, ds, d, 5, back=3)
    bs1, j0 = T.bars_hist(by, ds, d, 1, back=4)
    if i0 >= len(bs5) or j0 >= len(bs1):
        return None
    po = T.prev_ohlc(d)
    if po is None:
        return None
    c5, v5 = [b["c"] for b in bs5], [b["v"] for b in bs5]
    ind = dict(ma20=T.sma(c5, 20), vma20=T.sma(v5, 20), vma5=T.sma(v5, 5), cci=cci(bs5, 20), wr=willr(bs5, 7),
               rsi=T.rsi(c5, 14), sar=sar(bs5), sto12=stoch_slow(bs5, 12, 7, 7), sto20=stoch_slow(bs5, 20, 5, 3),
               macd=T.macd(c5, 12, 26, 9)[2])
    _, ind["pdi"], ind["mdi"] = T.adx(bs5, 14)
    c1 = [b["c"] for b in bs1]
    wl = {n: walls(c1, n) for n in (20, 33, 60, 112, 224)}
    today1 = bs1[j0:]
    P = (po["h"] + po["l"] + po["c"]) / 3
    piv = dict(P=P, R1=2 * P - po["l"], R2=P + po["h"] - po["l"], R3=P + 2 * po["h"] - 2 * po["l"],
               R4=P + 3 * po["h"] - 3 * po["l"])
    # 피봇 지지 쪽 거울 (숏 쪽 '여유' 계산용)
    piv_s = dict(S1=2 * P - po["h"], S2=P - (po["h"] - po["l"]), S3=P - 2 * (po["h"] - po["l"]), S4=P - 3 * (po["h"] - po["l"]))
    return dict(d=d, bs5=bs5, i0=i0, ind=ind, today1=today1, j0=j0, wl=wl, po=po, piv=piv, piv_s=piv_s, b1=by[d])


def levels_at(D, m_end):
    """5분봉이 m_end 분(정규장 시작부터, 그 봉 마지막 1분 포함)까지 끝났을 때 아는 레벨들"""
    xs = [b for b in D["today1"] if b["m"] <= m_end]
    if not xs:
        return None
    dh, dl = max(b["h"] for b in xs), min(b["l"] for b in xs)
    hi, lo = max(dh, D["po"]["h"]), min(dl, D["po"]["l"])
    k = D["j0"] + len(xs) - 1
    L = dict(GWANMUN=lo + 0.764 * (hi - lo), BADAK=lo + 0.618 * (hi - lo), TAECHO=(hi + lo) / 2,
             S_GWANMUN=lo + 0.236 * (hi - lo), S_BADAK=lo + 0.382 * (hi - lo), HALF=(dh + dl) / 2, **D["piv"], **D["piv_s"],
             PDH=D["po"]["h"], PDL=D["po"]["l"])
    for n in (20, 33, 60, 112, 224):
        L[f"W{n}"] = D["wl"][n][k]
    return L


def signal(D, i, name, side):
    ind, bs = D["ind"], D["bs5"]
    b, p = bs[i], bs[i - 1]
    up = side > 0
    if name == "MAJIP":
        vok = ind["vma20"][i] is not None and b["v"] >= ind["vma20"][i] * 1.6 and b["v"] >= p["v"] * 1.6
        ma, mp = ind["ma20"][i], ind["ma20"][i - 1]
        if not vok or ma is None or mp is None:
            return False
        return (b["c"] > ma and p["c"] <= mp) if up else (b["c"] < ma and p["c"] >= mp)
    if name == "VOL":
        vok = ind["vma5"][i] is not None and b["v"] > ind["vma5"][i] * 1.5 and b["v"] > p["v"] * 1.5
        return vok and ((b["c"] > b["o"]) if up else (b["c"] < b["o"]))
    zero = [0.0] * len(bs)
    if name == "CCI":
        return cross_up(ind["cci"], zero, i) if up else cross_dn(ind["cci"], zero, i)
    if name == "DMI":
        return cross_up(ind["pdi"], ind["mdi"], i) if up else cross_dn(ind["pdi"], ind["mdi"], i)
    if name == "RSI":
        return cross_up(ind["rsi"], [60.0] * len(bs), i) if up else cross_dn(ind["rsi"], [40.0] * len(bs), i)
    if name == "WR":
        return cross_up(ind["wr"], [-80.0] * len(bs), i) if up else cross_dn(ind["wr"], [-20.0] * len(bs), i)
    if name == "SAR":
        cs = [x["c"] for x in bs]
        return cross_up(cs, ind["sar"], i) if up else cross_dn(cs, ind["sar"], i)
    if name in ("STO12", "STO20"):
        k, dd = ind["sto12"] if name == "STO12" else ind["sto20"]
        if up:
            return cross_up(k, dd, i) and dd[i] is not None and dd[i] < 20
        return cross_dn(k, dd, i) and dd[i] is not None and dd[i] > 80
    if name == "MACD":
        return cross_up(ind["macd"], zero, i) if up else cross_dn(ind["macd"], zero, i)
    raise ValueError(name)


def context_ok(L, c, ctx, side):
    if ctx == "NONE":
        return True
    up = side > 0
    if ctx == "TAECHO":
        return c > L["TAECHO"] if up else c < L["TAECHO"]
    if ctx == "BADAK":
        return c > L["BADAK"] if up else c < L["S_BADAK"]
    if ctx == "GWANMUN":
        return c > L["GWANMUN"] if up else c < L["S_GWANMUN"]
    if ctx == "PIVOT":
        return c > L["P"] if up else c < L["P"]
    if ctx == "HALF":
        return c > L["HALF"] if up else c < L["HALF"]
    if ctx == "ROOM":
        if up:
            keys = ["GWANMUN", "BADAK", "TAECHO", "R1", "R2", "R3", "R4", "PDH", "W20", "W33", "W60", "W112", "W224"]
            above = [L[k] for k in keys if L.get(k) is not None and L[k] > c]
            return not above or min(above) / c - 1 >= 0.01
        keys = ["S_GWANMUN", "S_BADAK", "TAECHO", "P", "S1", "S2", "S3", "S4", "PDL", "W20", "W33", "W60", "W112", "W224"]
        below = [L[k] for k in keys if L.get(k) is not None and L[k] < c]
        return not below or 1 - max(below) / c >= 0.01
    raise ValueError(ctx)


_tc = {}


def do_trade(D, i, side, ex):
    b = D["bs5"][i]
    m_in = b["m"] + 5
    key = (D["d"], m_in, side, ex, round(b["l"], 4), round(b["h"], 4))
    if key not in _tc:
        if ex == "X1":
            stop = b["l"] * 0.999 if side > 0 else b["h"] * 1.001
            _tc[key] = T.trade(D["b1"], D["d"], m_in, side, stop=stop, tp_R=2.0, hold=120)
        else:
            _tc[key] = T.trade(D["b1"], D["d"], m_in, side, sd=0.015, tp=0.03, hold=120, smin=0.015)
    return _tc[key]


def run_combo_day(D, cond, ex):
    """cond(D, i, side, L) → bool. 하루 매매 목록"""
    out = []
    busy = None
    for i in range(max(D["i0"], 2), len(D["bs5"]) - 1):
        b = D["bs5"][i]
        if not (WIN_A <= b["m"] <= WIN_B) or len(out) >= MAX_PER_DAY:
            continue
        if busy is not None and T.t_utc(D["d"], b["m"] + 5) < busy:
            continue
        L = None
        for side in (1, -1):
            if L is None:
                L = levels_at(D, b["m"] + 4)
                if L is None:
                    break
            if cond(D, i, side, L):
                t = do_trade(D, i, side, ex)
                if t:
                    out.append(t)
                    busy = t["t_out"]
                break
    return out


def combo_a(sig, ctx, flt):
    def cond(D, i, side, L):
        if not signal(D, i, sig, side):
            return False
        if flt == "MA20SLOPE":
            ma = D["ind"]["ma20"]
            if ma[i] is None or ma[i - 1] is None or (ma[i] - ma[i - 1]) * side <= 0:
                return False
        return context_ok(L, D["bs5"][i]["c"], ctx, side)
    return cond


def combo_b(lv, rx):
    def cond(D, i, side, L):
        x = L.get(lv)
        if x is None:
            return False
        bs = D["bs5"]
        b, p = bs[i], bs[i - 1]
        up = side > 0
        if rx == "BREAK":
            return (p["c"] <= x < b["c"]) if up else (p["c"] >= x > b["c"])
        if rx == "RETEST":
            # 직전 6봉 안에 돌파가 있었고, 이 봉이 레벨 ±0.2% 로 돌아와 같은 쪽 같은 방향 봉으로 마감
            brk = any((bs[j - 1]["c"] <= x < bs[j]["c"]) if up else (bs[j - 1]["c"] >= x > bs[j]["c"])
                      for j in range(max(D["i0"], i - 6), i))
            if not brk:
                return False
            if up:
                return b["l"] <= x * 1.002 and b["c"] > x and b["c"] > b["o"]
            return b["h"] >= x * 0.998 and b["c"] < x and b["c"] < b["o"]
        if rx == "BOUNCE":
            if up:
                return p["c"] > x and b["l"] <= x * 1.001 and b["c"] > x and b["c"] > b["o"]
            return p["c"] < x and b["h"] >= x * 0.999 and b["c"] < x and b["c"] < b["o"]
        if rx == "FAIL":
            # 롱 = 아래로 0.2% 이상 찔렀다가 레벨 위로 마감(가짜 하향 돌파) / 숏 = 위로 찔렀다가 아래 마감
            if up:
                return p["c"] >= x and b["l"] <= x * 0.998 and b["c"] > x
            return p["c"] <= x and b["h"] >= x * 1.002 and b["c"] < x
        raise ValueError(rx)
    return cond


def combos():
    out = []
    for s in SIGNALS:
        for c in CONTEXTS:
            for f in FILTERS:
                for e in EXITS:
                    out.append((f"A|{s}|{c}|{f}|{e}", combo_a(s, c, f), e))
    for lv in LEVELS:
        for rx in REACTS:
            out.append((f"B|{lv}|{rx}", combo_b(lv, rx), "X1"))
    assert len(out) == N_COMBOS, len(out)
    return out


def tstat(R):
    return st.mean(R) / (st.stdev(R) / math.sqrt(len(R))) if len(R) > 1 and st.stdev(R) > 0 else float("nan")


def main(smoke=False):
    by, ds = H.all_days()
    per = ["smoke"] if smoke else ["full", "old"]
    days = {p: H.data(p)[1] for p in per}
    prepared = {}
    for p in per:
        for d in days[p]:
            if d not in prepared:
                prepared[d] = prep_day(by, ds, d)
    cs = combos()
    res = {}
    for name, cond, ex in cs:
        res[name] = {}
        for p in per:
            tr = []
            for d in days[p]:
                D = prepared[d]
                if D:
                    tr += run_combo_day(D, cond, ex)
            res[name][p] = tr
    if smoke:
        for name in list(res)[:400]:
            n = len(res[name]["smoke"])
            if n:
                print(name, n, round(sum(t["R"] for t in res[name]["smoke"]), 2))
        print("smoke ok", len(res))
        return
    base = {p: H.base_trades(p) for p in per}
    mb = {p: H.metrics(base[p], days[p]) for p in per}
    rows = []
    for name, _, _ in cs:
        mf, mo = H.metrics(res[name]["full"], days["full"]), H.metrics(res[name]["old"], days["old"])
        R2 = [t["R"] for t in res[name]["full"] + res[name]["old"]]
        t2 = tstat(R2) if R2 else float("nan")
        has = mf.get("n", 0) > 0
        c = {"n≥75": mf.get("n", 0) >= 75,
             "full>②": has and mf["sum"] > mb["full"]["sum"],
             "비용0.3%>0": has and mf["mean_cost2"] > 0,
             "낙폭≥−8": has and mf["maxdd"] >= -8,
             "old>0": mo.get("n", 0) > 0 and mo["sum"] > 0,
             f"t2≥{T_BONF}": R2 != [] and t2 >= T_BONF}
        k5 = all(list(c.values())[:5])
        v = "통과" if k5 and c[f"t2≥{T_BONF}"] else ("준통과" if k5 else "불통과")
        rows.append(dict(id=name, verdict=v, checks=c, full=mf, old=mo, sum2=sum(R2), n2=len(R2), t2=t2))
    out = RES / "k001_results.jsonl"
    with open(out, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    rows.sort(key=lambda r: -r["sum2"])
    f = lambda m: (f"{m['n']:>4}회 {m['win']:.0%} {m['mean']:+.2f}R 합 {m['sum']:+6.1f}R 낙폭 {m['maxdd']:+5.1f}") if m.get("n") else "   0회"
    print(f"\n② full {f(mb['full'])} | old {f(mb['old'])}")
    print(f"통과 {sum(r['verdict'] == '통과' for r in rows)} · 준통과 {sum(r['verdict'] == '준통과' for r in rows)} · 조합 {len(rows)}")
    print("\n2년 합계 상위 25")
    for r in rows[:25]:
        print(f"  {r['verdict']:<4} {r['id']:<36} full {f(r['full'])} | old {f(r['old'])} | 2년 {r['n2']}회 {r['sum2']:+.1f}R t {r['t2']:.2f}")


if __name__ == "__main__":
    smoke = len(sys.argv) > 1 and sys.argv[1] == "--smoke"
    if not smoke:
        H.guard(__file__)
    main(smoke)
