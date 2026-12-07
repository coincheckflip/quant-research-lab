# -*- coding: utf-8 -*-
"""sw_lab.py — 트랙 SW 스윙 1~3일 (S1~S6, 일봉). 숫자는 queue_m.md '트랙 SW' 그대로 + 아래 '결과 보기 전 더한 정의'. 2026-10-13 고정.
데이터: research/data_ext/daily_long/ (SOXL 실제 2010-03-11~, SOXX 2001-07~). SOXL 상장 전은 SOXX 일간(시·고·저·종, 직전 종가 대비) ×3 − 연 0.95% 합성(복리, 하루 리셋).
신호 = SOXX 일봉(S 트랙 기본, 문턱 % 는 SOXL % ÷3) / 'SOXL 신호' = 같은 규칙을 레버리지 시리즈(L)로(문턱 % 그대로). 매매 = 항상 L 시리즈. 신호는 t 일 종가까지, 진입 = t+1 시가.
갭 (A) 보수: 손절선 아래/위로 시가가 열리면 시가 체결, 장중 닿으면 손절가, 같은 날 손절·익절 둘 다면 손절. (C) 주말 넘김 금지: 직전 거래일과 다음 거래일 사이가 2일 넘으면(주말·연휴) 마지막 거래일 종가 청산.
 (B) 연장시간은 1분봉 기간(2024-10~)만 가능 → 별도 도구 sw_ext.py.
계좌: 매매수익률(SOXL%) = 방향×(청산/진입−1) − 0.08% − 펀딩 0.03%×보유 밤수. 계좌(3배) = 3×수익률, SOXL 이 진입가 대비 −33.3% 이상 불리하면 강제 정리(계좌 −100%, 횟수 기록).
[결과 보기 전 더한 정의] 포지션 하나(보유 중 신호 무시) · 최대 보유 10거래일(S1 c) · S1(a)(b) 에도 손절 −6%, S3·S4 손절 −5%, S5 손절 −8%, S2 손절 −8% · S6 손절 = 박스 중간(SOXL % 로 환산, 2~8% 로 자름) ·
 '보유 n일' 보고 줄 = 진입 시가부터 n 번 밤(청산 = 진입일 +n 거래일 종가, 규칙의 손절 포함) n=1,2,3.
"""
import numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "research/data_ext/daily_long"
COST, FUND = 0.0008, 0.0003
A_END, B_END, REC, NEW = pd.Timestamp("2019-12-31"), pd.Timestamp("2026-09-22"), pd.Timestamp("2025-10-01"), pd.Timestamp("2026-09-23")


def rd(n):
    return pd.read_csv(D / f"{n}.csv", parse_dates=["Date"]).set_index("Date").astype(float)


def build(drop_last_partial=True):
    x, s = rd("SOXX"), rd("SOXL")
    if drop_last_partial:               # 마지막 행이 오늘(미완성)일 수 있어 SOXL 1분봉 완성일까지만
        x, s = x[x.index <= "2026-10-12"], s[s.index <= "2026-10-12"]
    first = s.index[0]
    x = x[x.index.isin(x.index)]
    pc = x.Close.shift(1)
    syn = pd.DataFrame(index=x.index)
    fee = 0.0095 / 252
    for c in ("Open", "High", "Low", "Close"):
        syn[c] = 3 * (x[c] / pc - 1) - (fee if c == "Close" else 0)
    syn = syn.iloc[1:]
    cl = 30.0 * (1 + syn.Close).cumprod()
    prev = cl.shift(1).fillna(30.0)
    L = pd.DataFrame({"Open": prev * (1 + syn.Open), "High": prev * (1 + syn.High), "Low": prev * (1 + syn.Low), "Close": cl})
    L = L[L.index < first]
    L = pd.concat([L, s[["Open", "High", "Low", "Close"]]])
    idx = L.index.intersection(x.index)
    return x.loc[idx], L.loc[idx], first


X, L, FIRST = build()
dates = X.index
N = len(dates)
LO, LH, LL, LC = (L[c].to_numpy() for c in ("Open", "High", "Low", "Close"))
XO, XH, XL, XC = (X[c].to_numpy() for c in ("Open", "High", "Low", "Close"))
gapday = np.r_[(dates[1:] - dates[:-1]).days.to_numpy() > 3 - 1, False]     # i 다음 거래일이 2일 넘게 뒤(주말·연휴)
wk = np.r_[((dates[1:] - dates[:-1]).days.to_numpy() >= 2), False]
SMA5X = pd.Series(XC).rolling(5).mean().to_numpy(); SMA50X = pd.Series(XC).rolling(50).mean().to_numpy()


def sim(i, side, stop, tp=None, mode=("nights", 2), noweek=False, cap=10):
    """진입 i 일 시가. 반환 (수익률, 청산 인덱스, 강제정리, 갭손실초과)"""
    e = LO[i]
    sl = e * (1 - side * stop)
    tg = e * (1 + side * tp) if tp else None
    j = i
    while True:
        o, h, l, c = LO[j], LH[j], LL[j], LC[j]
        hit = None
        if j > i:       # 갭
            if (o <= sl) if side > 0 else (o >= sl): hit = o
            elif tg is not None and ((o >= tg) if side > 0 else (o <= tg)): hit = o
        if hit is None:
            if (l <= sl) if side > 0 else (h >= sl): hit = sl
            elif tg is not None and ((h >= tg) if side > 0 else (l <= tg)): hit = tg
        if hit is not None: px = hit; break
        k = j - i
        end = False
        if mode[0] == "nights": end = k >= mode[1]
        elif mode[0] == "ma5": end = (XC[j] < SMA5X[j]) if side > 0 else (XC[j] > SMA5X[j])
        elif mode[0] == "ma5s5": end = ((XC[j] > SMA5X[j]) if side > 0 else (XC[j] < SMA5X[j])) and k >= 1
        elif mode[0] == "flag": end = not mode[1][j]
        if k >= cap: end = True
        if mode[0] == "nights": cap_n = mode[1]
        if noweek and wk[j]: end = True
        if j >= N - 1: end = True
        if end: px = c; break
        j += 1
    r = side * (px / e - 1)
    liq = r <= -1 / 3
    if liq: r = -1 / 3
    nights = j - i
    ret = r - COST - FUND * nights
    over = (-r - stop) > 0.02 if r < 0 else False
    return ret, j, liq, over


def run(signals, side_stop, mode, tp=None, noweek=False, cap=10, start=0):
    """signals: [(i_signal_day, side)] → 진입 i+1 시가. 포지션 하나."""
    out = []; busy = -1
    for (i, side) in signals:
        k = i + 1
        if k >= N or k <= busy or (FIRST - pd.Timedelta(days=4) <= dates[k] <= FIRST + pd.Timedelta(days=5)) or k < start: continue
        stp = side_stop(k, side) if callable(side_stop) else side_stop
        if stp is None: continue
        ret, j, liq, over = sim(k, side, stp, tp, mode, noweek, cap)
        out.append((dates[k], side, ret, j - k, liq, over, dates[j]))
        busy = j
    return out


def per(d):
    return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")


def pstat(tr, lev=3):
    if not tr: return dict(n=0)
    r = np.array([t[2] for t in tr]); ds = [t[0] for t in tr]
    acc = np.maximum(-1.0, lev * r); acc = np.where([t[4] for t in tr], -1.0, acc)
    eq = np.cumprod(1 + acc); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
    st = cur = 0
    for v in r:
        cur = cur + 1 if v <= 0 else 0; st = max(st, cur)
    return dict(n=len(r), win=float((r > 0).mean()), mean=float(r.mean()), dd=float((eq / pk - 1).min()), eq=float(eq[-1]), maxloss=float(acc.min()),
                streak=st, liq=int(sum(t[4] for t in tr)), over=int(sum(t[5] for t in tr)), longs=int(sum(1 for t in tr if t[1] > 0)))


def split(tr):
    return {p: pstat([t for t in tr if per(t[0]) == p]) for p in ("앞", "뒤", "새")} | {"최근": pstat([t for t in tr if t[0] >= REC])} | {"전체": pstat(tr)}


# ── 신호
def sig_series(src):
    """src='X' SOXX(문턱 ÷3), 'L' 레버리지(문턱 그대로) → (O,H,L,C, k)"""
    return ((XO, XH, XL, XC), 1 / 3) if src == "X" else ((LO, LH, LL, LC), 1.0)


def S1(src):
    (o, h, l, c), k = sig_series(src); out = []
    cs = pd.Series(c); hi = cs.shift(1).rolling(20).max().to_numpy(); lo = cs.shift(1).rolling(20).min().to_numpy()
    for i in range(21, N):
        if c[i] > hi[i]: out.append((i, 1))
        elif c[i] < lo[i]: out.append((i, -1))
    return out


def S3(src, rev=False):
    (o, h, l, c), k = sig_series(src); out = []
    for i in range(1, N):
        r = c[i] / c[i - 1] - 1
        if abs(r) < 0.08 * k or h[i] <= l[i]: continue
        pos = (c[i] - l[i]) / (h[i] - l[i])
        if not rev:
            if r > 0 and pos >= 0.8: out.append((i, 1))
            if r < 0 and pos <= 0.2: out.append((i, -1))
        else:
            if r > 0 and pos <= 0.4: out.append((i, -1))
            if r < 0 and pos >= 0.6: out.append((i, 1))
    return out


def rsi2():
    d = np.diff(XC, prepend=np.nan); up = pd.Series(np.clip(d, 0, None)).ewm(alpha=0.5, adjust=False).mean(); dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=0.5, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()


def S5(src="X"):
    r2 = rsi2(); out = []
    for i in range(55, N):
        if XC[i] > SMA50X[i] and ((XC[i] < XC[i - 1] < XC[i - 2] < XC[i - 3]) or r2[i] < 10): out.append((i, 1))
    return out


def S6(src="X"):
    hs, ls = pd.Series(XH), pd.Series(XL)
    w10 = (hs.rolling(10).max() - ls.rolling(10).min()) / pd.Series(XC)
    avg60 = w10.shift(1).rolling(60).mean()
    out = []; boxes = {}
    bh = hs.shift(1).rolling(10).max().to_numpy(); bl = ls.shift(1).rolling(10).min().to_numpy()
    wprev = w10.shift(1).to_numpy(); a60 = avg60.shift(1).to_numpy()
    for i in range(80, N):
        if not np.isfinite(wprev[i]) or not np.isfinite(a60[i]): continue
        if wprev[i] <= 0.6 * a60[i]:
            if XC[i] > bh[i]: out.append((i, 1)); boxes[i] = (bh[i] + bl[i]) / 2
            elif XC[i] < bl[i]: out.append((i, -1)); boxes[i] = (bh[i] + bl[i]) / 2
    return out, boxes


def S2_flags():
    """일봉 '한 방향 상승/하락'(고점↑·저점↑·종가>직전 고점 / 반대) + 그날 이전에 완성된 마지막 주봉의 한 방향 상승/하락."""
    up = np.zeros(N, bool); dn = np.zeros(N, bool)
    for i in range(1, N):
        up[i] = XH[i] > XH[i - 1] and XL[i] > XL[i - 1] and XC[i] > XH[i - 1]
        dn[i] = XH[i] < XH[i - 1] and XL[i] < XL[i - 1] and XC[i] < XL[i - 1]
    iso = X.index.isocalendar()
    wid = (iso.year.astype(int) * 100 + iso.week.astype(int)).to_numpy()
    df = pd.DataFrame({"w": wid, "H": XH, "L": XL, "C": XC})
    wb = df.groupby("w", sort=False).agg(H=("H", "max"), L=("L", "min"), C=("C", "last"))
    wup = ((wb.H > wb.H.shift(1)) & (wb.L > wb.L.shift(1)) & (wb.C > wb.H.shift(1))).to_dict()
    wdn = ((wb.H < wb.H.shift(1)) & (wb.L < wb.L.shift(1)) & (wb.C < wb.L.shift(1))).to_dict()
    order = list(wb.index)
    prevw = {w: order[k - 1] for k, w in enumerate(order) if k > 0}
    wk_up = np.zeros(N, bool); wk_dn = np.zeros(N, bool)
    for i in range(N):
        pw = prevw.get(wid[i])
        if pw is not None: wk_up[i] = wup[pw]; wk_dn[i] = wdn[pw]
    return up, dn, wk_up, wk_dn


def S2():
    up, dn, wup, wdn = S2_flags(); out = []
    for i in range(2, N):
        if up[i] and up[i - 1] and not wdn[i]: out.append((i, 1))
        elif dn[i] and dn[i - 1] and not wup[i]: out.append((i, -1))
    return out, up, dn
