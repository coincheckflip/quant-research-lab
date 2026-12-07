# -*- coding: utf-8 -*-
"""
own_lab2.py — 자체 수식 2차 묶음 (트랙 L, 2026-10-09). 규칙·근거는 research/queue_l.md '2차 묶음 후보' 그대로 (결과 보기 전에 고정).
평가·청산·비용·진입 마감은 own_lab.py 와 같다.
  L8  레버리지 괴리: (SOXL 시가 대비) − 3×(SOXX 시가 대비), |괴리| ≥ 1.0% 처음 → 괴리 반대 방향. 손절 1.5%.
  L9  대장주 확산 따라잡기: NVDA·AMD·AVGO·MU·TSM 5/5 가 시가 위(아래)인데 SOXL 시가 대비 그 방향 +0.5% 미만 → 그 방향. 손절 1.5%.
  L10 전일 막판 흐름: 전일 15:00~16:00 수익률 ±2% 이상 → 오늘 10:00~11:00 첫 VWAP 터치 봉(0.2% 안) 이 그 방향으로 마감하면 진입.
      손절 = 터치 봉 반대 끝(1~2.5%).
  L11 이른 고점: 그날 고가(저가)가 10:30 이전 봉에서 나오고 11:00 봉 끝까지 안 깨지면 11:00 에 반대 방향.
      (고가·저가 둘 다 해당하면 쉼) 손절 = 그날 고가(저가) 위 0.2% (1~2.5%).
  L12 큰손 VWAP: 그때까지 1분봉 중 거래량 상위 10% 봉들만의 VWAP. 5분봉 종가가 큰손 VWAP 를 아래→위로 처음 마감하면 롱(반대는 숏).
      손절 = 신호 봉 반대 끝(1~2.5%).
  L2b L2 변형 1번: 이례일 판정을 '시간보정 거래량 RVT ≥ 1.5 이고 시가 대비 |수익률| ≥ 1%' 로 바꾼 첫 깊은 눌림(38~62%).
"""
from datetime import date

import numpy as np
import pandas as pd

import own_lab as OL

SYMS = ("SOXX", "NVDA", "AMD", "AVGO", "MU", "TSM")


def load_other(sym):
    df = pd.read_csv(OL.ROOT / f"toss_data/soxl_lab/{sym}_1m.csv", usecols=["ts_utc", "open", "close"])
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date
    df["m"] = st.dt.hour * 60 + st.dt.minute - 570
    df = df[(df.m >= 0) & (df.m < 390)]
    out = {}
    for d, x in df.groupby("d"):
        if x.m.min() != 0:
            continue
        c = np.full(390, np.nan)
        c[x.m.to_numpy(int)] = x.close.to_numpy(float)
        c = pd.Series(c).ffill().to_numpy()
        out[d] = (float(x.open.iloc[x.m.argmin()]), c)
    return out


def bar_end(b, i):
    return int(b["m"][i]) + 4          # 그 5분봉의 마지막 1분


def sig_L8(x, ctx):
    sx = ctx["SOXX"].get(x["d"])
    if not sx:
        return None
    b, o0 = x["b"], x["o"][0]
    for i in range(len(b["m"])):
        if b["m"][i] < OL.T0 or b["m"][i] > OL.T1:
            continue
        k = bar_end(b, i)
        if np.isnan(sx[1][k]):
            continue
        div = (b["c"][i] / o0 - 1) - 3 * (sx[1][k] / sx[0] - 1)
        if abs(div) >= 0.01:
            return i, (-1 if div > 0 else 1), 0.015
    return None


def sig_L9(x, ctx):
    names = [ctx[s].get(x["d"]) for s in ("NVDA", "AMD", "AVGO", "MU", "TSM")]
    if any(n is None for n in names):
        return None
    b, o0 = x["b"], x["o"][0]
    for i in range(len(b["m"])):
        if b["m"][i] < OL.T0 or b["m"][i] > OL.T1:
            continue
        k = bar_end(b, i)
        ups = sum(1 for n in names if n[1][k] > n[0])
        dns = sum(1 for n in names if n[1][k] < n[0])
        r = b["c"][i] / o0 - 1
        if ups == 5 and r < 0.005:
            return i, 1, 0.015
        if dns == 5 and r > -0.005:
            return i, -1, 0.015
    return None


def vwap5(b):
    tp = (b["h"] + b["l"] + b["c"]) / 3
    return np.cumsum(tp * b["v"]) / np.maximum(np.cumsum(b["v"]), 1)


def sig_L10(x, ctx):
    pv = ctx["prev"]
    if pv is None:
        return None
    pm, pc = pv["m"], pv["c"]
    s0 = np.flatnonzero(pm >= 330)
    if len(s0) < 30:
        return None
    r = pc[-1] / pv["o"][s0[0]] - 1
    if abs(r) < 0.02:
        return None
    s = 1 if r > 0 else -1
    b = x["b"]
    vw = vwap5(b)
    for i in range(len(b["m"])):
        if b["m"][i] < 30 or b["m"][i] > 85:
            continue
        touch = b["l"][i] <= vw[i] * 1.002 if s > 0 else b["h"][i] >= vw[i] * 0.998
        if touch:
            if s * (b["c"][i] - b["o"][i]) > 0 and s * (b["c"][i] - vw[i]) > 0:
                ref = b["l"][i] if s > 0 else b["h"][i]
                return i, s, OL.clip_sd(s * (b["c"][i] - ref) / b["c"][i])
            return None            # 첫 터치에서 방향 확인 실패면 그날 끝
    return None


def sig_L11(x, ctx):
    b = x["b"]
    idx = np.flatnonzero(b["m"] == 85)          # 10:55~11:00 봉
    if not len(idx):
        return None
    i = int(idx[0])
    hi, lo = b["h"][:i + 1].max(), b["l"][:i + 1].min()
    ih, il = int(np.argmax(b["h"][:i + 1])), int(np.argmin(b["l"][:i + 1]))
    early_h, early_l = b["m"][ih] < 60, b["m"][il] < 60
    if early_h == early_l:
        return None
    c = b["c"][i]
    if early_h:
        return i, -1, OL.clip_sd((hi * 1.002 - c) / c)
    return i, 1, OL.clip_sd((c - lo * 0.998) / c)


def sig_L12(x, ctx):
    m, h, l, c, v = x["m"], x["h"], x["l"], x["c"], x["v"]
    b = x["b"]
    prev_side = None
    for i in range(len(b["m"])):
        k = np.searchsorted(m, bar_end(b, i), side="right")
        if k < 30:
            continue
        vv = v[:k]
        thr = np.quantile(vv, 0.9)
        sel = vv >= thr
        tp = ((h[:k] + l[:k] + c[:k]) / 3)[sel]
        big = (tp * vv[sel]).sum() / max(vv[sel].sum(), 1)
        side = 1 if b["c"][i] > big else -1
        if prev_side is not None and side != prev_side and OL.T0 <= b["m"][i] <= OL.T1:
            ref = b["l"][i] if side > 0 else b["h"][i]
            return i, side, OL.clip_sd(side * (b["c"][i] - ref) / b["c"][i])
        prev_side = side
    return None


def sig_L2b(x, ctx):
    pf = ctx["pf"]
    b, o0 = x["b"], x["o"][0]
    cv = np.cumsum(b["v"])
    active, s, ext, low_since = False, 0, None, None
    for i in range(len(b["m"])):
        k = b["m"][i] // 5
        r = b["c"][i] / o0 - 1
        if not active:
            if b["m"][i] <= OL.T1 and pf[1][k] > 0 and cv[i] / pf[1][k] >= 1.5 and abs(r) >= 0.01:
                active, s = True, (1 if r > 0 else -1)
                ext = b["h"][i] if s > 0 else b["l"][i]
            continue
        ext = max(ext, b["h"][i]) if s > 0 else min(ext, b["l"][i])
        span = s * (ext - o0)
        pull = b["l"][i] if s > 0 else b["h"][i]
        low_since = pull if low_since is None else (min(low_since, pull) if s > 0 else max(low_since, pull))
        if span <= 0 or b["m"][i] < OL.T0 or b["m"][i] > OL.T1:
            continue
        deep = s * (ext - low_since) / span
        if 0.38 <= deep <= 0.62 and s * (b["c"][i] - b["o"][i]) > 0:
            return i, s, OL.clip_sd(s * (b["c"][i] - low_since) / b["c"][i])
    return None


SIGS = {"L8 레버리지 괴리": sig_L8, "L9 대장주 확산 따라잡기": sig_L9, "L10 전일 막판 흐름": sig_L10,
        "L11 이른 고점·저점 반대": sig_L11, "L12 큰손 VWAP 교차": sig_L12, "L2b 거래 이례일 첫 깊은 눌림": sig_L2b}


def main():
    days = OL.load()
    pfs = OL.profiles(days)
    other = {s: load_other(s) for s in SYMS}
    rows = []
    for idx, x in enumerate(days):
        if pfs[idx] is None:
            continue
        ctx = dict(other, pf=pfs[idx], prev=days[idx - 1] if idx > 0 else None)
        for nm, fn in SIGS.items():
            sg = fn(x, ctx)
            if not sg:
                continue
            i, s, sd = sg
            for ex, (tp, hold) in OL.EXITS.items():
                t = OL.trade(x, i, s, sd, tp, hold)
                if t:
                    t.update(sig=nm, ex=ex)
                    rows.append(t)
    T = pd.DataFrame(rows)
    T.to_csv(OL.ROOT / "research/dd/own_lab2_trades.csv", index=False, encoding="utf-8-sig")

    def cell(x):
        return "0" if len(x) == 0 else f"{len(x)}회 {(x.R > 0).mean():.0%} 평균 {x.R.mean():+.2f} 합 {x.R.sum():+.1f}R"
    L = ["# own_lab2 — 자체 수식 2차 묶음 (트랙 L)", "", "규칙은 queue_l.md · 파일 머리말(결과 보기 전에 고정).", "",
         "| 수식 | 청산 | 앞 (~2025-09) | 뒤 (2025-10~2026-09-22) | 최근 9/1~ | 앞뒤 모두 + |", "|---|---|---|---|---|---|"]
    for (nm, ex), g in T.groupby(["sig", "ex"]):
        a, b, c = g[g.d <= OL.A_END], g[(g.d > OL.A_END) & (g.d <= OL.B_END)], g[g.d > date(2026, 8, 31)]
        ok = len(a) >= 20 and len(b) >= 20 and a.R.mean() > 0 and b.R.mean() > 0
        L.append(f"| {nm} | {ex} | {cell(a)} | {cell(b)} | {cell(c)} | {'**예**' if ok else ''} |")
    (OL.ROOT / "research/reports/own_lab2.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
