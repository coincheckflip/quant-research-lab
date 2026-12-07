# -*- coding: utf-8 -*-
"""
n_search.py — N-search 새벽(장 후반) 1~2% 익절 대규모 탐색 (트랙 N, queue_m.md 'N-search')

[결과 보기 전에 고정 — 2026-10-12]
진입: 12:00/12:30/13:00/13:30/14:00 ET 고정 시각의 1분봉 시가 (신호는 그 전에 완성된 봉만). 하루 한 번, 포지션 하나.
청산 조합 = 익절{0.5,0.75,1,1.5,2}% x 손절{1,1.5,2,2.5,3}% x 시간손절{14:30,15:00,15:30,없음(15:55)} x 본전이동{끔,켬(+0.5% 닿으면 손절=진입가)}
  시간손절: 그 분 시가에서 손실 중이면 정리. 같은 1분 손절·익절 동시면 손절. 15:55 시가 강제 청산. 비용 0.08%. 손절 체결 = 정확히 손절가(갭 무시).
방향 규칙 = 기본 12개 x {따라, 반대}. 필터 = 8종(상태별). 판정은 워크포워드 대표(v3) — 표의 상위 줄 고르기 금지.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import own_lab as L0

ROOT = L0.ROOT
COST = 0.0008
TIMES = [150, 180, 210, 240, 270]          # 12:00 12:30 13:00 13:30 14:00 ET (정규장 시작 후 분)
TPS = [0.005, 0.0075, 0.01, 0.015, 0.02]
SLS = [0.01, 0.015, 0.02, 0.025, 0.03]
TSM = [300, 330, 360, None]                # 14:30 15:00 15:30 없음
BES = [False, True]
EOD = 385
NC = len(TPS) * len(SLS) * len(BES) * len(TSM)
BIG = 10 ** 6


def combos():
    return [(tp, sl, be, ts) for tp in TPS for sl in SLS for be in BES for ts in TSM]


CB = combos()
CB_TP = np.array([c[0] for c in CB]); CB_SL = np.array([c[1] for c in CB]); CB_BE = np.array([c[2] for c in CB])
CB_TS = np.array([(c[3] if c[3] else -1) for c in CB])
TP_IDX = np.array([TPS.index(c[0]) for c in CB]); SL_IDX = np.array([SLS.index(c[1]) for c in CB])


def sim(x, j, s, e=None):
    """진입 j(분봉 인덱스) 방향 s → 청산 조합 NC 개의 순수익(비용 포함) 벡터. e 가 주어지면 그 가격(지정가 체결)이 진입가"""
    m = x["m"]; e = x["o"][j] if e is None else e
    kE = int(np.searchsorted(m, EOD)); kE = min(kE, len(m) - 1)
    sl_ = slice(j, kE)
    h, l, o = x["h"][sl_], x["l"][sl_], x["o"][sl_]
    if s > 0:
        fav = h / e - 1; adv = 1 - l / e
    else:
        fav = 1 - l / e; adv = h / e - 1
    cF = np.maximum.accumulate(fav); cA = np.maximum.accumulate(adv)
    n = len(fav)
    iT = np.searchsorted(cF, np.array(TPS), side="left")      # n 이면 안 닿음
    iS = np.searchsorted(cA, np.array(SLS), side="left")
    iB = int(np.searchsorted(cF, 0.005, side="left"))
    back = np.flatnonzero(adv >= 0)                          # 진입가를 되밟은 봉
    if iB < n:
        q = np.searchsorted(back, iB, side="right")
        iBS = int(back[q]) if q < len(back) else n
    else:
        iBS = n
    exit_px = x["o"][kE] if kE < len(m) else x["c"][-1]
    eod_ret = s * (exit_px / e - 1)
    key = np.full(NC, float(n)); ret = np.full(NC, eod_ret)     # 기본: EOD
    kT = iT[TP_IDX]; kS = iS[SL_IDX]
    # 시간 손절 (그 분 시가에서 손실 중이면 정리) — 키 = 인덱스 - 0.5
    for ts in (300, 330, 360):
        kt = int(np.searchsorted(m[sl_], ts))
        if kt >= n: continue
        r_t = s * (o[kt] / e - 1)
        if r_t < 0:
            msk = CB_TS == ts
            key[msk] = kt - 0.5; ret[msk] = r_t
    # 이벤트 합치기: 키가 가장 작은 것, 동률이면 손절류 우선
    for cand_key, cand_ret, valid in (
        (kT.astype(float) + 0.2, CB_TP.astype(float), kT < n),             # 익절
        (kS.astype(float) + 0.0, -CB_SL, kS < n),                          # 손절
        (np.full(NC, float(iBS)) - 0.05, np.zeros(NC), CB_BE & (iBS < n)),  # 본전 손절
    ):
        better = valid & (cand_key < key)
        key = np.where(better, cand_key, key); ret = np.where(better, cand_ret, ret)
    # 손절 vs 익절 같은 봉: 손절키 k+0.0 < 익절키 k+0.2 → 손절 우선. 본전손절은 BE 발동 봉 다음부터라 k+0.1 OK
    return ret - COST


def load_other(name):
    p = ROOT / f"toss_data/soxl_lab/{name}_1m.csv"
    df = pd.read_csv(p, usecols=["ts_utc", "open", "close"])
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date; df["m"] = st.dt.hour * 60 + st.dt.minute - 570
    df = df[(df.m >= 0) & (df.m < 390)]
    out = {}
    for d, x in df.groupby("d"):
        a = np.full(390, np.nan); a[x.m.to_numpy(int)] = x.close.to_numpy(float)
        a = pd.Series(a).ffill().to_numpy()
        out[d] = (float(x.open.iloc[0]) if len(x) else np.nan, a)
    return out


def ema(a, n):
    k = 2 / (n + 1); r = np.empty(len(a)); r[0] = a[0]
    for i in range(1, len(a)):
        r[i] = r[i - 1] * (1 - k) + a[i] * k
    return r


# ---------------- 날마다 특징 (진입 전 완성된 봉만) ----------------
def daily_ext():
    out = {}
    for nm in ("VIX", "SOXX", "DXY", "TNX"):
        p = ROOT / f"research/data_ext/daily/{nm}.csv"
        if p.exists():
            df = pd.read_csv(p); df["date"] = pd.to_datetime(df.date).dt.date
            out[nm] = df.set_index("date")
    return out


EXTRA = ("TLT", "USO", "AMD", "AVGO", "MU", "TSM")
EXTRA_KEYS = tuple(k.lower() for k in EXTRA)


def features(days, other):
    """F[T] = dict of arrays over days. NaN = 알 수 없음"""
    nd = len(days)
    dc = np.array([x["c"][-1] for x in days]); do = np.array([x["o"][0] for x in days])
    prevc = np.r_[np.nan, dc[:-1]]
    F = {}
    for T in TIMES:
        f = {k: np.full(nd, np.nan) for k in EXTRA_KEYS + (
            "am", "vw", "pc", "pos", "r30", "lunch", "ema", "f30", "qqq", "volr30", "d5", "gap", "vwdist",
            "amrng", "cumv", "amabs", "posn", "vixch", "j", "soxx", "gapfill", "nearhl", "newhl", "pdlast",
            "uup", "ief", "nvda", "lag", "slope", "aroon", "obv", "streak", "eff", "rv")}
        for i, x in enumerate(days):
            m = x["m"]; j = int(np.searchsorted(m, T))
            if j >= len(m) or m[j] - T > 2 or j < 100: continue
            f["j"][i] = j
            c, h, l, v, o = x["c"][:j], x["h"][:j], x["l"][:j], x["v"][:j], x["o"][:j]
            p = c[-1]; o0 = x["o"][0]
            tp_ = (h + l + c) / 3; vw = (tp_ * v).sum() / max(v.sum(), 1)
            f["am"][i] = p / o0 - 1
            f["vw"][i] = p / vw - 1
            f["vwdist"][i] = abs(p / vw - 1)
            f["pc"][i] = p / prevc[i] - 1 if np.isfinite(prevc[i]) else np.nan
            f["gap"][i] = o0 / prevc[i] - 1 if np.isfinite(prevc[i]) else np.nan
            hi, lo = h.max(), l.min()
            f["pos"][i] = (p - lo) / (hi - lo) if hi > lo else 0.5
            f["amrng"][i] = hi / lo - 1
            f["cumv"][i] = v.sum()
            k30 = max(0, j - 30)
            f["r30"][i] = p / c[k30] - 1 if j > 30 else np.nan
            f["volr30"][i] = v[k30:].sum() / max(v[max(0, k30 - 30):k30].sum(), 1)
            f["f30"][i] = c[29] / o0 - 1
            f["amabs"][i] = max(abs(hi / o0 - 1), abs(lo / o0 - 1))
            if T >= 210:
                a, b = np.searchsorted(m, 150), np.searchsorted(m, 210)
                lh, ll = h[a:b].max(), l[a:b].min()
                f["lunch"][i] = 1 if p > lh * 1.001 else (-1 if p < ll * 0.999 else 0)
            hi12 = h[:150].max(); lo12 = l[:150].min()
            f["newhl"][i] = 1 if (T > 150 and h[150:].max() > hi12 * 1.0005) and not (l[150:].min() < lo12 * 0.9995 and np.argmin(l[150:]) > np.argmax(h[150:])) else (-1 if (T > 150 and l[150:].min() < lo12 * 0.9995) else 0)
            f["nearhl"][i] = 1 if p >= hi * 0.9975 else (-1 if p <= lo * 1.0025 else 0)
            if np.isfinite(prevc[i]):
                f["gapfill"][i] = 1 if (o0 / prevc[i] - 1 > 0.005 and p > prevc[i]) else (-1 if (o0 / prevc[i] - 1 < -0.005 and p < prevc[i]) else 0)
            xp = days[i - 1] if i > 0 else None
            if xp is not None:
                mp = xp["m"]; q = np.searchsorted(mp, 330)
                f["pdlast"][i] = xp["c"][-1] / xp["c"][q] - 1
            for nm in ("UUP", "IEF", "NVDA") + EXTRA:
                if nm in other and x["d"] in other[nm]:
                    q0, qa = other[nm][x["d"]]
                    f[nm.lower()][i] = qa[T - 1] / q0 - 1 if np.isfinite(q0) and np.isfinite(qa[T - 1]) else np.nan
            if np.isfinite(f["soxx"][i]): f["lag"][i] = 3 * f["soxx"][i] - f["am"][i]
            w = c[-60:]; xs = np.arange(len(w)); f["slope"][i] = np.polyfit(xs, w, 1)[0] * len(w) / w.mean()
            kk0 = int(np.searchsorted(x["b"]["m"], T)); hh5 = x["b"]["h"][:kk0]; ll5 = x["b"]["l"][:kk0]
            if kk0 > 26:
                a25h, a25l = hh5[-25:], ll5[-25:]
                f["aroon"][i] = (np.argmax(a25h) - np.argmin(a25l)) / 24.0
            f["obv"][i] = ((c[-60:] - o[-60:]) * v[-60:]).sum() / max(v[-60:].sum(), 1) / p
            cl5 = x["b"]["c"][:kk0]; op5 = x["b"]["o"][:kk0]
            f["streak"][i] = (np.sum(cl5[-6:] > op5[-6:]) - np.sum(cl5[-6:] < op5[-6:])) if kk0 >= 6 else np.nan
            rr = np.abs(np.diff(c) / c[:-1]).sum(); f["eff"][i] = abs(c[-1] / c[0] - 1) / rr if rr > 0 else np.nan
            f["rv"][i] = np.std(np.diff(c) / c[:-1])
            b5 = x["b"]; kk = int(np.searchsorted(b5["m"], T))
            c5 = b5["c"][:kk]
            if len(c5) > 55:
                f["ema"][i] = np.sign(ema(c5, 20)[-1] - ema(c5, 50)[-1])
            if "QQQ" in other:
                d = x["d"]
                if d in other["QQQ"]:
                    q0, qa = other["QQQ"][d]
                    f["qqq"][i] = qa[T - 1] / q0 - 1
            if "SOXX" in other:
                d = x["d"]
                if d in other["SOXX"]:
                    q0, qa = other["SOXX"][d]
                    f["soxx"][i] = qa[T - 1] / q0 - 1
        d5 = np.full(nd, np.nan); d5[6:] = dc[5:-1] / dc[:-6] - 1; f["d5"] = d5
        # 직전 20일 같은 시각 값 대비 분위 (그날 이전만)
        for key in ("amrng", "cumv", "rv"):
            a = f[key]; r = np.full(nd, np.nan)
            for i in range(20, nd):
                w = a[i - 20:i]; w = w[np.isfinite(w)]
                if len(w) >= 10 and np.isfinite(a[i]): r[i] = (w < a[i]).mean()
            f[key + "_q"] = r
        F[T] = f
    return F


def vix_prev_change(days, ext):
    if "VIX" not in ext: return np.full(len(days), np.nan)
    v = ext["VIX"]["Close"]; out = []
    for x in days:
        prior = v[v.index < x["d"]]
        out.append(prior.iloc[-1] / prior.iloc[-2] - 1 if len(prior) >= 2 else np.nan)
    return np.array(out)


# ---------------- 방향 규칙 (+1 롱 / -1 숏 / 0 거래 안 함) ----------------
def sg(a, thr=0.0):
    a = np.asarray(a, float); r = np.zeros(len(a)); r[a > thr] = 1; r[a < -thr] = -1; r[~np.isfinite(a)] = 0
    return r


def dir_rules(f, vixch, T):
    base = {
        "AM_trend": sg(f["am"], 0.005),
        "VWAP_side": sg(f["vw"], 0.002),
        "PrevClose": sg(f["pc"], 0.005),
        "RangePos": sg(f["pos"] - 0.5, 0.15),
        "Last30": sg(f["r30"], 0.004),
        "LunchBreak": f["lunch"] if T >= 210 else np.zeros(len(f["am"])),
        "EMA2050": np.nan_to_num(f["ema"]),
        "First30": sg(f["f30"], 0.005),
        "QQQ_am": sg(f["qqq"], 0.002),
        "Vol30Move": sg(f["r30"] * (f["volr30"] > 1.2), 0.004),
        "Daily5": sg(f["d5"], 0.02),
        "GapDir": sg(f["gap"], 0.01),
        "SOXX_am": sg(f["soxx"], 0.002),
        "VIX_prev": -sg(vixch, 0.03),
        "GapFillState": np.nan_to_num(f["gapfill"]),
        "NearHiLo": np.nan_to_num(f["nearhl"]),
        "NewHL_after12": np.nan_to_num(f["newhl"]) if T > 150 else np.zeros(len(f["am"])),
        "PrevDayLastHr": sg(f["pdlast"], 0.01),
        "UUP_am": sg(f["uup"], 0.001),
        "IEF_am": sg(f["ief"], 0.001),
        "NVDA_am": sg(f["nvda"], 0.005),
        "SOXX_lead": sg(f["lag"], 0.005),
        "Slope60": sg(f["slope"], 0.003),
        "Aroon25": sg(f["aroon"], 0.5),
        "VolDelta60": sg(f["obv"], 0.0003),
        "Streak6": sg(f["streak"], 3),
        "DXY_prev": -sg(f.get("dxy", np.zeros(len(f["am"]))), 0.003),
        "TNX_prev": -sg(f.get("tnx", np.zeros(len(f["am"]))), 0.01),          # VIX 전날 오르면 숏 (따라 = 위험회피)
    }
    out = {}
    for k, v in base.items():
        out[k + "+"] = np.nan_to_num(v); out[k + "-"] = -np.nan_to_num(v)
    return out


def filters(f, days, T):
    nd = len(days)
    wd = np.array([x["d"].weekday() for x in days])
    q = f["amrng_q"]; qv = f["cumv_q"]
    out = {"none": np.ones(nd, bool)}
    out["amrng_lo"] = q < 1 / 3; out["amrng_mid"] = (q >= 1 / 3) & (q < 2 / 3); out["amrng_hi"] = q >= 2 / 3
    out["vwdist_near"] = f["vwdist"] < 0.005; out["vwdist_far"] = f["vwdist"] >= 0.005
    out["vol_hi"] = qv >= 0.5; out["vol_lo"] = qv < 0.5
    out["gap_big"] = np.abs(f["gap"]) >= 0.01; out["gap_small"] = np.abs(f["gap"]) < 0.01
    dcl = np.array([x["c"][-1] for x in days]); pu = np.zeros(nd, bool); pu[2:] = dcl[1:-1] > dcl[:-2]
    out["prev_up"] = pu
    out["prev_dn"] = ~out["prev_up"]
    out["am3_big"] = f["amabs"] >= 0.03; out["am3_small"] = f["amabs"] < 0.03
    out["pos_top"] = f["pos"] >= 2 / 3; out["pos_mid"] = (f["pos"] >= 1 / 3) & (f["pos"] < 2 / 3); out["pos_bot"] = f["pos"] < 1 / 3
    rq = f["rv_q"]; out["rv_hi"] = rq >= 0.5; out["rv_lo"] = rq < 0.5
    out["eff_hi"] = f["eff"] >= 0.1; out["eff_lo"] = f["eff"] < 0.1
    out["r30_big"] = np.abs(f["r30"]) >= 0.01; out["r30_small"] = np.abs(f["r30"]) < 0.01
    out["d5_up"] = f["d5"] > 0; out["d5_dn"] = f["d5"] <= 0
    out["event"] = f["_event"]; out["noevent"] = ~f["_event"]
    out["vix_hi"] = f["_vixhi"]; out["vix_lo"] = ~f["_vixhi"]
    for w, nm in enumerate(["mon", "tue", "wed", "thu", "fri"]):
        out["wd_" + nm] = wd == w
    return out


# ---------------- 평가 ----------------
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
WF_START = date(2025, 4, 1)


TRIG = {}
TRIG_E = {}
TRIG_NAMES = ()


def build_R(days):
    R = {}
    for T in TIMES + list(TRIG_NAMES):
        for s in (1, -1):
            R[(T, s)] = np.full((len(days), NC), np.nan, np.float32)
    J = {}
    for i, x in enumerate(days):
        m = x["m"]
        for T in TIMES:
            j = int(np.searchsorted(m, T))
            if j >= len(m) or m[j] - T > 2 or j < 100: continue
            for s in (1, -1):
                R[(T, s)][i] = sim(x, j, s)
        for nm in TRIG_NAMES:
            jj = TRIG[nm][0][i]
            if np.isfinite(jj):
                ee = TRIG_E[nm][i] if nm in TRIG_E else None
                for s in (1, -1):
                    R[(nm, s)][i] = sim(x, int(jj), s, ee)
    return R


def months_between(a, b):
    out = []; y, mo = a.year, a.month
    while (y, mo) <= (b.year, b.month):
        out.append((y, mo)); mo += 1
        if mo > 12: y += 1; mo = 1
    return out


def evaluate(days, R, dirs, flts, wf=True, topk=5, name=""):
    """dirs[T] = {이름: 부호 배열}, flts[T] = {이름: bool 배열}. 반환 요약"""
    nd = len(days)
    dts = np.array([x["d"] for x in days])
    isA = dts <= A_END; isB = (dts > A_END) & (dts <= B_END); isN = dts > B_END
    warm = np.arange(nd) >= 20
    ym = np.array([(d.year, d.month) for d in dts])
    mlist = months_between(WF_START, B_END)
    # 월 -> (trailing 시작일 인덱스, 월 시작/끝 인덱스)
    mid = {}
    for (y, mo) in mlist:
        ms = date(y, mo, 1)
        ps = date(y - 1, mo + 6, 1) if mo <= 6 else date(y, mo - 6, 1)
        te = date(y + (mo == 12), mo % 12 + 1, 1)
        a = np.searchsorted(dts, ps); b = np.searchsorted(dts, ms); c = np.searchsorted(dts, te)
        mid[(y, mo)] = (a, b, b, c)
    rows = []; cand = {m: [] for m in mlist}
    parts = {}
    ngroups = 0
    for T in dirs:
        for dn, sign in dirs[T].items():
            for fn, fm in flts[T].items():
                ok = (sign != 0) & fm & warm & np.isfinite(R[(T, 1)][:, 0])
                if ok.sum() < 20: continue
                ngroups += 1
                M = np.where((sign > 0)[:, None], R[(T, 1)], R[(T, -1)])
                M = np.where(ok[:, None], M, np.nan)
                res = {}
                for pn, pm in (("A", isA), ("B", isB), ("N", isN)):
                    sub = M[pm]; cnt = np.isfinite(sub).sum(0)
                    with np.errstate(all="ignore"):
                        mean = np.nanmean(sub, 0)
                        win = np.nansum(sub > 0.0, 0) / np.maximum(cnt, 1)
                    res[pn] = (cnt, mean, win)
                rows.append(((T, dn, fn), res))
                if wf:
                    Z = np.nan_to_num(M); C = np.isfinite(M).astype(np.float32)
                    S1 = np.vstack([np.zeros((1, NC)), np.cumsum(Z, 0)]); S2 = np.vstack([np.zeros((1, NC)), np.cumsum(Z * Z, 0)])
                    SC = np.vstack([np.zeros((1, NC)), np.cumsum(C, 0)])
                    for mm in mlist:
                        a, b, _, c = mid[mm]
                        n = SC[b] - SC[a]
                        with np.errstate(all="ignore"):
                            mu = (S1[b] - S1[a]) / n
                            sd = np.sqrt(np.maximum((S2[b] - S2[a]) / n - mu * mu, 0) * n / np.maximum(n - 1, 1))
                            lcb = mu - 1.645 * sd / np.sqrt(n)
                        lcb[n < 15] = -9
                        top = np.argsort(-lcb)[:topk]
                        for k in top:
                            if lcb[k] > -9:
                                seg = M[b:c, k]
                                cand[mm].append((float(lcb[k]), (T, dn, fn, int(k)), seg[np.isfinite(seg)].astype(float), int(np.isfinite(seg).sum())))
    return dict(rows=rows, cand=cand, ngroups=ngroups, mlist=mlist, isA=isA, isB=isB)


def wf_summary(ev, topk=5):
    out = {"top1": [], "top5": []}; picks = {}
    for mm in ev["mlist"]:
        c = sorted(ev["cand"][mm], key=lambda t: -t[0])
        picks[mm] = c[:topk]
        if c:
            out["top1"].append((mm, c[0][2]))
            for t in c[:topk]:
                out["top5"].append((mm, t[2]))
    return out, picks


# ---------------- 날 단위 값 + 트리거 진입 ----------------
def day_level(days, F, ext):
    nd = len(days)
    ev = set()
    p = ROOT / "research/data_ext/earnings.csv"
    if p.exists():
        e = pd.read_csv(p)
        ev = set(pd.to_datetime(e.reported_date).dt.date)
    isev = np.zeros(nd, bool)
    for i, x in enumerate(days):
        isev[i] = x["d"] in ev or (i > 0 and days[i - 1]["d"] in ev)
    vixhi = np.zeros(nd, bool); dxy = np.full(nd, np.nan); tnx = np.full(nd, np.nan)
    if "VIX" in ext:
        v = ext["VIX"]["Close"]
        for i, x in enumerate(days):
            pr = v[v.index < x["d"]]
            if len(pr) >= 21: vixhi[i] = pr.iloc[-1] > pr.iloc[-21:-1].median()
    for nm, arr in (("DXY", dxy), ("TNX", tnx)):
        if nm in ext:
            v = ext[nm]["Close"]
            for i, x in enumerate(days):
                pr = v[v.index < x["d"]]
                if len(pr) >= 2: arr[i] = pr.iloc[-1] / pr.iloc[-2] - 1
    for T in F:
        F[T]["_event"] = isev; F[T]["_vixhi"] = vixhi; F[T]["dxy"] = dxy; F[T]["tnx"] = tnx


def build_triggers(days):
    """12:00~14:25 ET 사이 '처음 켜지는 봉' 진입. TRIG[name] = (j 배열(NaN 가능), 부호 배열)"""
    global TRIG, TRIG_NAMES
    nd = len(days)
    names = ["TR_VWAPcross", "TR_NewHL", "TR_Move5", "TR_LunchBrk", "TR_Burst"]
    TRIG = {k: (np.full(nd, np.nan), np.zeros(nd)) for k in names}
    for i, x in enumerate(days):
        m, o, h, l, c, v = x["m"], x["o"], x["h"], x["l"], x["c"], x["v"]
        b = x["b"]; bm = b["m"]
        tpv = (h + l + c) / 3; cvw = np.cumsum(tpv * v) / np.maximum(np.cumsum(v), 1)
        a12 = int(np.searchsorted(m, 150)); hi12 = h[:a12].max(); lo12 = l[:a12].min()
        a13 = int(np.searchsorted(m, 210))
        lh, ll = (h[a12:a13].max(), l[a12:a13].min()) if a13 > a12 else (np.nan, np.nan)

        def put(name, jmin_end, sgn):       # jmin_end = 신호 봉이 끝나는 분(정규장 시작 후)
            if TRIG[name][0][i] == TRIG[name][0][i]: return
            j = int(np.searchsorted(m, jmin_end))
            if j < len(m) and m[j] <= 295 and m[j] - jmin_end <= 2:
                TRIG[name][0][i] = j; TRIG[name][1][i] = sgn
        # 1분 기반
        for k in range(a12, len(m) - 1):
            if m[k] >= 295: break
            end = m[k] + 1
            if h[k] > hi12 * 1.0005: put("TR_NewHL", end, 1)
            elif l[k] < lo12 * 0.9995: put("TR_NewHL", end, -1)
            if TRIG["TR_NewHL"][0][i] == TRIG["TR_NewHL"][0][i]: break
        # 5분 기반
        vol5 = b["v"]
        for q in range(len(bm)):
            if bm[q] < 150 or bm[q] > 290: continue
            end = bm[q] + 5
            kk = int(np.searchsorted(m, bm[q])); ke = int(np.searchsorted(m, end)) - 1
            if ke < 0 or ke >= len(m): continue
            cc = b["c"][q]; oo = b["o"][q]
            vw = cvw[ke]
            pc_ = b["c"][q - 1] if q > 0 else cc
            pvw = cvw[max(int(np.searchsorted(m, bm[q])) - 1, 0)]
            if pc_ < pvw and cc > vw: put("TR_VWAPcross", end, 1)
            if pc_ > pvw and cc < vw: put("TR_VWAPcross", end, -1)
            if abs(cc / oo - 1) >= 0.008: put("TR_Move5", end, 1 if cc > oo else -1)
            if bm[q] >= 210 and np.isfinite(lh):
                if cc > lh * 1.003: put("TR_LunchBrk", end, 1)
                elif cc < ll * 0.997: put("TR_LunchBrk", end, -1)
            if q >= 12:
                av = vol5[q - 12:q].mean()
                if av > 0 and vol5[q] >= 2 * av and abs(cc / oo - 1) >= 0.005: put("TR_Burst", end, 1 if cc > oo else -1)
    TRIG_NAMES = tuple(names)
    return TRIG


# ---------------- v5: 추적 손절 / 분할 익절 청산 (같은 진입) ----------------
# [결과 전 고정] 추적형 12개: 활성화 {0.5,1.0}% × 추적폭 {0.5,1.0}% × 손절 {1.5,2.5,3.0}% (익절 없음, 활성화 뒤 '최고가 − 추적폭' 이탈 시 청산, 15:55 강제)
#                분할형 4개: +1.0% 에서 절반 익절, 나머지는 '진입가 이상으로 최고가 − 추적폭' 이탈 청산 · 손절 {2,3}% × 추적폭 {0.5,1.0}%
CB2 = [(a, sl, False, int(round(tr * 1000))) for a in (0.005, 0.01) for tr in (0.005, 0.01) for sl in (0.015, 0.025, 0.03)] + \
      [(0.01, sl, True, int(round(tr * 1000))) for sl in (0.02, 0.03) for tr in (0.005, 0.01)]


def sim2(x, j, s):
    m = x["m"]; e = x["o"][j]
    kE = min(int(np.searchsorted(m, EOD)), len(m) - 1)
    h, l = x["h"][j:kE], x["l"][j:kE]; n = len(h)
    if s > 0: fav = h / e - 1; adv = 1 - l / e; fl = l / e - 1
    else: fav = 1 - l / e; adv = h / e - 1; fl = 1 - h / e
    cF = np.maximum.accumulate(fav); cA = np.maximum.accumulate(adv)
    prevpk = np.r_[0.0, cF[:-1]]
    exit_px = x["o"][kE] if kE < len(m) else x["c"][-1]
    eod = s * (exit_px / e - 1)
    out = np.empty(len(CB2))
    for ci, (a, sl, part, trm) in enumerate(CB2):
        tr = trm / 1000.0
        iS = int(np.searchsorted(cA, sl))
        if not part:
            ia = int(np.searchsorted(cF, a))
            ex_k, ex_r = n, eod
            if ia < n:
                cond = np.flatnonzero((fl[ia + 1:] <= prevpk[ia + 1:] - tr))
                if len(cond):
                    k = ia + 1 + int(cond[0]); ex_k = k; ex_r = max(prevpk[k] - tr, fl[k]) if False else (prevpk[k] - tr)
            if iS < n and iS <= ex_k: out[ci] = -sl
            else: out[ci] = ex_r
        else:
            i1 = int(np.searchsorted(cF, a))
            if iS < n and iS <= i1: out[ci] = -sl
            elif i1 >= n: out[ci] = eod
            else:
                ex_r = eod
                cond = np.flatnonzero(fl[i1 + 1:] <= np.maximum(prevpk[i1 + 1:] - tr, 0.0))
                if len(cond):
                    k = i1 + 1 + int(cond[0]); ex_r = max(prevpk[k] - tr, 0.0)
                out[ci] = 0.5 * a + 0.5 * ex_r
    return out - COST


def build_R2(days):
    R = {}
    for T in TIMES + list(TRIG_NAMES):
        for s in (1, -1):
            R[(T, s)] = np.full((len(days), len(CB2)), np.nan, np.float32)
    for i, x in enumerate(days):
        m = x["m"]
        for T in TIMES:
            j = int(np.searchsorted(m, T))
            if j >= len(m) or m[j] - T > 2 or j < 100: continue
            for s in (1, -1): R[(T, s)][i] = sim2(x, j, s)
        for nm in TRIG_NAMES:
            jj = TRIG[nm][0][i]
            if np.isfinite(jj):
                for s in (1, -1): R[(nm, s)][i] = sim2(x, int(jj), s)
    return R


# ---------------- v6: 가격대 터치 진입 (지정가 체결 가정) ----------------
# [결과 전 고정] 12:00~14:25 ET 에 처음으로 (직전 분까지의 VWAP | 그날 시가) ± k% 를 고가/저가가 터치하는 분: 그 가격에 체결, 다음 분부터 청산 판정.
# 직전 봉 종가가 띠 안일 때만 터치로 인정(이미 밖인 날 제외), 시가가 레벨을 넘어 갭이면 시가 체결. k ∈ {1.0, 1.5, 2.0, 3.0}%. 위쪽 터치 = 신호 +1, 아래쪽 = -1. '따라'=신호 방향, '반대'=그 반대. 같은 분에 둘 다 닿으면 제외.
BAND_K = (0.01, 0.015, 0.02, 0.03)


def build_bands(days):
    global TRIG, TRIG_E, TRIG_NAMES
    nd = len(days); names = []
    TRIG = {}; TRIG_E = {}
    for base in ("VW", "OP"):
        for k in BAND_K:
            nm = f"BAND_{base}{k*100:g}"; names.append(nm)
            TRIG[nm] = (np.full(nd, np.nan), np.zeros(nd)); TRIG_E[nm] = np.full(nd, np.nan)
    for i, x in enumerate(days):
        m, h, l, c, v, o = x["m"], x["h"], x["l"], x["c"], x["v"], x["o"]
        tpv = (h + l + c) / 3; cv = np.cumsum(tpv * v); cvv = np.maximum(np.cumsum(v), 1)
        o0 = o[0]; a12 = int(np.searchsorted(m, 150))
        for nm in names:
            k = float(nm.split("VW")[-1] if "VW" in nm else nm.split("OP")[-1]) / 100
            for q in range(a12, len(m) - 1):
                if m[q] > 290: break
                lvl_c = (cv[q - 1] / cvv[q - 1]) if nm.startswith("BAND_VW") else o0
                up, dn = lvl_c * (1 + k), lvl_c * (1 - k)
                if not (dn < c[q - 1] < up): continue      # 직전 봉 종가가 띠 안일 때만 '처음 닿음' (이미 밖이면 건너뜀 — 첫 판에서 이 조건 빠져 시가 대비 이미 +1%인 날을 레벨 가격에 사는 미래정보 버그가 있었음)
                tu, td = h[q] >= up, l[q] <= dn
                if tu and td: break
                if tu or td:
                    TRIG[nm][0][i] = q + 1; TRIG[nm][1][i] = 1 if tu else -1; TRIG_E[nm][i] = (max(up, o[q]) if tu else min(dn, o[q]))
                    break
    TRIG_NAMES = tuple(names)


# ---------------- v7: 변동성 비례 청산 (익절·손절을 직전 20일 일간 σ 의 배수로) ----------------
# [결과 전 고정] σ = 직전 20거래일 종가→종가 수익률 표준편차(그날 전까지). 익절 {0.10,0.15,0.20,0.30,0.40}σ × 손절 {0.30,0.45,0.60,0.75,0.90}σ
# × 시간손절 × 본전이동(본전 발동선은 0.5% 고정) = 200. 라벨은 배수/100 로 저장(보고서 '익절/손절' 칸의 10 = 0.10σ).
TPM = [0.10, 0.15, 0.20, 0.30, 0.40]
SLM = [0.30, 0.45, 0.60, 0.75, 0.90]
CB3 = [(a / 100, b / 100, be, ts) for a in TPM for b in SLM for be in BES for ts in TSM]


def sim_scaled(x, j, s, sig):
    global TPS, SLS, CB_TP, CB_SL
    sv = (TPS, SLS, CB_TP, CB_SL)
    TPS = [a * sig for a in TPM]; SLS = [b * sig for b in SLM]
    CB_TP = np.array([TPS[i] for i in TP_IDX]); CB_SL = np.array([SLS[i] for i in SL_IDX])
    try:
        return sim(x, j, s)
    finally:
        TPS, SLS, CB_TP, CB_SL = sv


def build_R3(days):
    dc = np.array([x["c"][-1] for x in days]); ret = np.r_[np.nan, dc[1:] / dc[:-1] - 1]
    R = {}
    for T in TIMES + list(TRIG_NAMES):
        for s in (1, -1): R[(T, s)] = np.full((len(days), NC), np.nan, np.float32)
    for i, x in enumerate(days):
        if i < 21: continue
        sig = float(np.std(ret[i - 20:i], ddof=1)); m = x["m"]
        for T in TIMES:
            j = int(np.searchsorted(m, T))
            if j >= len(m) or m[j] - T > 2 or j < 100: continue
            for s in (1, -1): R[(T, s)][i] = sim_scaled(x, j, s, sig)
        for nm in TRIG_NAMES:
            jj = TRIG[nm][0][i]
            if np.isfinite(jj):
                for s in (1, -1): R[(nm, s)][i] = sim_scaled(x, int(jj), s, sig)
    return R
OTHER = {}
