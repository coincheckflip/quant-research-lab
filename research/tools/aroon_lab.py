# -*- coding: utf-8 -*-
"""
aroon_lab.py — 아룬 크로스 다듬기: '하루 여러 번 · 손익비 좋은 1~2% 구간' (2026-10-07 사용자 요청, 트랙 J)

목표 (사용자): 10월 말~3월에 빠르게 수익. 승률 반반이라도 손익비 좋은 자리가 '자주' 오는 규칙. ② 를 이길 것.
판정 기준 (사용자 결정 2026-10-07): oos 매매 ≥ 110 · 합계 > ② (+29.8R) · 평균 > 0 · 낙폭 ≥ −16R (완화) + 복리 계좌가 ② 보다 커야 함.

[결과 보기 전에 고정한 것]  ← 아래 조합(48개)과 대표 선택 규칙은 결과를 본 뒤 고치지 않는다.
신호 (5분봉, 정규장 09:30~16:00 ET, 신호 봉 시작 10:00~15:00):
  아룬 Up/Down(N): 직전 N+1봉 중 최고가(최저가)가 나온 뒤 지난 봉 수로 계산 (가장 최근 것).
  롱 = Up 이 Down 을 위로 교차 & Up ≥ 70 / 숏 = Down 이 Up 을 위로 교차 & Down ≥ 70.  N = 25(엔진과 같음) · 14(더 자주).
필터 F: none · vwap(롱은 종가가 그날 VWAP 위, 숏은 아래) · ema(5분 EMA50 이 3봉 전보다 롱은 위·숏은 아래).
청산 X (모두 15:55 강제 청산, 같은 분 손절 우선, 비용 왕복 0.08%):
  F07_15 = 손절 0.7% · 익절 1.5% · 60분      F10_20 = 손절 1.0% · 익절 2.0% · 90분
  F10_30 = 손절 1.0% · 익절 3.0% · 120분     BAR2R  = 손절 신호 봉 끝(0.5~1.5%로 자름) · 익절 2R · 90분
하루 최대 매매 K: 1 · 3 (포지션은 하나씩, 청산 뒤 다음 신호부터 다시).
조합 = N 2 × F 3 × X 4 × K 2 = 48개.
대표(판정용, 사전 등록): 매달 직전 6개월 lcb(평균−표준오차, 매매 ≥ 30) 1등 조합을 그 달에 씀 → oos 2025-04-01 ~ 2026-09-22.
참고(사전 선택 하나): N25 · vwap · F10_20 · K3 — '추세 방향 + 1:2 손익비 + 하루 3번' 을 사용자 말대로 미리 고른 것.

복리: ① 1회 위험 2% (계좌 × 1.02^R 식) ② 계좌 전체 3배 · 4배 (가격 변동 × 배수, 비용 포함).
사용 (SOXL_cloud 폴더, 토큰 안 씀):  python research/tools/aroon_lab.py
결과: research/reports/aroon_lab.md · research/dd/aroon_lab_trades.csv
"""
import argparse
import itertools
import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COST = 0.0008
OOS_START, JUDGE_END = date(2025, 4, 1), date(2026, 9, 22)
NS = (25, 14)
FILTERS = ("none", "vwap", "ema")
EXITS = {"F07_15": (0.007, 0.015, 60), "F10_20": (0.010, 0.020, 90), "F10_30": (0.010, 0.030, 120), "BAR2R": (None, 2.0, 90)}
KS = (1, 3)
PRE = ("N25", "vwap", "F10_20", "K3")
BASE2 = dict(n=124, sum=29.8, dd=-5.8, acc2=2619, acc3=4861)   # ② (엔진 기준선, 같은 기간·비용) — 엔진 보고서 값


def load(path):
    df = pd.read_csv(path, usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    st = pd.to_datetime(df["ts_utc"], utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    m = st.dt.hour * 60 + st.dt.minute - 570
    df = df.assign(d=st.dt.date, m=m)
    df = df[(df.m >= 0) & (df.m < 390)].sort_values(["d", "m"]).reset_index(drop=True)
    return df


def aroon(h, l, n):
    N = len(h)
    up, dn = np.full(N, np.nan), np.full(N, np.nan)
    for i in range(n, N):
        wh, wl = h[i - n:i + 1], l[i - n:i + 1]
        since_h = n - int(np.flatnonzero(wh == wh.max())[-1])
        since_l = n - int(np.flatnonzero(wl == wl.min())[-1])
        up[i] = 100.0 * (n - since_h) / n
        dn[i] = 100.0 * (n - since_l) / n
    return up, dn


def prep(df):
    days = []
    for d, x in df.groupby("d"):
        if len(x) < 300:
            continue
        o, h, l, c, v, m = (x[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume", "m"))
        tp = (h + l + c) / 3
        cv = np.cumsum(v)
        vw1 = np.where(cv > 0, np.cumsum(tp * v) / np.maximum(cv, 1), c)
        g = (m // 5).astype(int)
        keys = np.unique(g)
        b = dict(o=[], h=[], l=[], c=[], m=[], vw=[], end=[])
        for k in keys:
            s = np.flatnonzero(g == k)
            b["o"].append(o[s[0]]); b["h"].append(h[s].max()); b["l"].append(l[s].min()); b["c"].append(c[s[-1]])
            b["m"].append(int(k * 5)); b["vw"].append(vw1[s[-1]]); b["end"].append(int(m[s[-1]]))
        days.append(dict(d=d, o=o, h=h, l=l, c=c, m=m.astype(int), b={k: np.array(v_) for k, v_ in b.items()}))
    # 5분봉 지표는 날을 이어 붙여 계산(예열)
    H = np.concatenate([x["b"]["h"] for x in days]); L = np.concatenate([x["b"]["l"] for x in days])
    C = np.concatenate([x["b"]["c"] for x in days])
    ema = np.empty_like(C); a = 2 / 51; ema[0] = C[0]
    for i in range(1, len(C)):
        ema[i] = a * C[i] + (1 - a) * ema[i - 1]
    ema_lag3 = np.r_[np.full(3, np.nan), ema[:-3]]
    ar = {n: aroon(H, L, n) for n in NS}
    pos = 0
    for x in days:
        k = len(x["b"]["c"])
        sl = slice(pos, pos + k)
        x["b"]["ema"] = ema[sl]
        x["b"]["ema3"] = ema_lag3[sl]
        for n in NS:
            up, dn = ar[n]
            x["b"][f"up{n}"], x["b"][f"dn{n}"] = up[sl], dn[sl]
            x["b"][f"up{n}p"] = np.r_[up[pos - 1] if pos else np.nan, up[sl][:-1]]
            x["b"][f"dn{n}p"] = np.r_[dn[pos - 1] if pos else np.nan, dn[sl][:-1]]
        pos += k
    return days


def signals(x, n, flt):
    b = x["b"]
    out = []
    for i in range(len(b["c"])):
        if b["m"][i] < 30 or b["m"][i] > 330:
            continue
        up, dn, upp, dnp = b[f"up{n}"][i], b[f"dn{n}"][i], b[f"up{n}p"][i], b[f"dn{n}p"][i]
        if np.isnan(upp) or np.isnan(dnp):
            continue
        for s in (1, -1):
            a1, a0, b1, b0 = (up, upp, dn, dnp) if s > 0 else (dn, dnp, up, upp)
            if not (a0 <= b0 and a1 > b1 and a1 >= 70):
                continue
            if flt == "vwap" and s * (b["c"][i] - b["vw"][i]) <= 0:
                continue
            if flt == "ema" and (np.isnan(b["ema3"][i]) or s * (b["ema"][i] - b["ema3"][i]) <= 0):
                continue
            ref = b["l"][i] if s > 0 else b["h"][i]
            out.append((int(b["end"][i]) + 1, s, float(ref)))
    return out


def run_day(x, sigs, ex, K):
    o, h, l, c, m = x["o"], x["h"], x["l"], x["c"], x["m"]
    trades, free_at = [], -1
    for t_in, s, ref in sigs:
        if len(trades) >= K or t_in <= free_at or t_in > 360:
            continue
        j = int(np.searchsorted(m, t_in))
        if j >= len(m):
            continue
        e = o[j]
        sl, tp, hold = EXITS[ex]
        if sl is None:
            sl = min(max(s * (e - ref) / e, 0.005), 0.015)
            tp = tp * sl
        stp, tgt = e * (1 - s * sl), e * (1 + s * tp)
        t_end = min(m[j] + hold, 385)
        px, why, k = None, "시간", j
        for k in range(j, len(m)):
            if m[k] >= t_end:
                px = o[k]; break
            if (l[k] <= stp) if s > 0 else (h[k] >= stp):
                px, why = (stp if k == j else (min(o[k], stp) if s > 0 else max(o[k], stp))), "손절"; break
            if (h[k] >= tgt) if s > 0 else (l[k] <= tgt):
                px, why = tgt, "익절"; break
        if px is None:
            px = c[k]
        ret = s * (px / e - 1) - COST
        trades.append(dict(d=x["d"], m_in=int(m[j]), m_out=int(m[k]), side=s, e=round(e, 4), px=round(px, 4), sl=sl, ret=ret, R=ret / sl, why=why))
        free_at = int(m[k])
    return trades


def stats(R):
    R = np.asarray(R, float)
    if len(R) == 0:
        return dict(n=0, sum=0.0, mean=0.0, wr=0.0, dd=0.0, t=float("nan"))
    cum = np.cumsum(R)
    dd = float((cum - np.maximum.accumulate(np.r_[0, cum])[1:]).min())
    t = float(R.mean() / (R.std(ddof=1) / math.sqrt(len(R)))) if len(R) > 2 and R.std() > 0 else float("nan")
    return dict(n=len(R), sum=float(R.sum()), mean=float(R.mean()), wr=float((R > 0).mean()), dd=dd, t=t)


def fmt(s):
    return f"{s['n']}회 · 승률 {s['wr']:.0%} · 합계 {s['sum']:+.1f}R · 평균 {s['mean']:+.3f}R · 낙폭 {s['dd']:+.1f}R · t {s['t']:.2f}"


def account(tr, mode):
    eq = pk = 15_000_000.0
    mdd, hit = 0.0, None
    for t in tr:
        eq *= (1 + 0.02 * t["R"]) if mode == "2%" else (1 + mode * t["ret"])
        eq = max(eq, 0.0)
        pk = max(pk, eq)
        mdd = min(mdd, eq / pk - 1 if pk > 0 else -1)
        if hit is None and eq >= 100_000_000:
            hit = t["d"]
    return eq, mdd, hit


def acc_str(tr):
    out = []
    for mode in ("2%", 3, 4):
        eq, mdd, hit = account(tr, mode)
        out.append(f"{'1회 위험 2%' if mode == '2%' else f'계좌 {mode}배'} {eq / 1e4:,.0f}만({mdd:+.0%}{', 1억 ' + str(hit) if hit else ''})")
    return " · ".join(out)


def month_key(d):
    return (d.year, d.month)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(ROOT / "toss_data" / "soxl_lab" / "SOXL_1m.csv"))
    a = ap.parse_args()
    days = prep(load(a.csv))
    days = [x for x in days if x["d"] <= JUDGE_END]
    combos = list(itertools.product(NS, FILTERS, EXITS, KS))
    res = {}
    for n, f, ex, K in combos:
        tr = []
        for x in days:
            tr += run_day(x, signals(x, n, f), ex, K)
        res[(f"N{n}", f, ex, f"K{K}")] = tr
    months = sorted({month_key(x["d"]) for x in days})
    by_m = {c: {} for c in res}
    for c, tr in res.items():
        for t in tr:
            by_m[c].setdefault(month_key(t["d"]), []).append(t)
    # 대표 워크포워드
    wf, picks = [], []
    for mk in months:
        if date(*mk, 1) < OOS_START:
            continue
        k = months.index(mk)
        prev = months[max(0, k - 6):k]
        best, bsc = None, -1e9
        for c in res:
            R = [t["R"] for p in prev for t in by_m[c].get(p, [])]
            if len(R) < 30:
                continue
            sc = np.mean(R) - np.std(R, ddof=1) / math.sqrt(len(R))
            if sc > bsc:
                best, bsc = c, sc
        if best:
            wf += by_m[best].get(mk, [])
            picks.append((mk, best, bsc))
    oos = lambda tr: [t for t in tr if t["d"] >= OOS_START]
    front = lambda tr: [t for t in tr if OOS_START <= t["d"] < date(2025, 10, 1)]
    back = lambda tr: [t for t in tr if t["d"] >= date(2025, 10, 1)]
    learn = lambda tr: [t for t in tr if t["d"] < OOS_START]

    def passes(s, tr):
        acc3 = account(tr, 3)[0] / 1e4
        return s["n"] >= 110 and s["sum"] > BASE2["sum"] and s["mean"] > 0 and s["dd"] >= -16 and acc3 > BASE2["acc3"]

    L = ["# 트랙 J — 아룬 크로스 다듬기 (하루 여러 번 · 손익비)", "",
         f"oos {OOS_START} ~ {JUDGE_END} · 비용 왕복 0.08% · 정규장 5분봉 신호 · 1분봉 체결/청산 · 조합 {len(res)}개(사전 고정).",
         f"판정(사용자 2026-10-07): 매매 ≥110 · 합계 > ② +{BASE2['sum']}R · 평균 > 0 · 낙폭 ≥ −16R · 계좌 3배 복리 > ② {BASE2['acc3']:,}만.",
         f"② (같은 기간·비용): {BASE2['n']}회 +{BASE2['sum']}R 낙폭 {BASE2['dd']}R · 2% 위험 {BASE2['acc2']:,}만 · 3배 {BASE2['acc3']:,}만.", ""]
    s = stats([t["R"] for t in wf])
    L += ["## 대표 (사전 등록: 매달 직전 6개월 lcb 1등 조합)", "",
          f"- oos {fmt(s)} → **{'통과' if passes(s, wf) else '불통과'}**",
          f"- 앞 2025-04~09 {fmt(stats([t['R'] for t in front(wf)]))}",
          f"- 뒤 2025-10~ {fmt(stats([t['R'] for t in back(wf)]))}",
          f"- 복리: {acc_str(wf)}",
          f"- 하루 평균 매매 {len(wf) / max(1, len({t['d'] for t in wf})):.2f}회(매매한 날 기준) · 매매한 날 {len({t['d'] for t in wf})}일", "",
          "달마다 고른 조합: " + " / ".join(f"{y}-{m:02d} {'·'.join(c)}" for (y, m), c, _ in picks), ""]
    pre = res[PRE]
    sp = stats([t["R"] for t in oos(pre)])
    L += ["## 참고: 사전 선택 하나 (N25 · vwap · F10_20 · K3)", "",
          f"- oos {fmt(sp)} → {'통과' if passes(sp, oos(pre)) else '불통과'}",
          f"- 앞 {fmt(stats([t['R'] for t in front(pre)]))} · 뒤 {fmt(stats([t['R'] for t in back(pre)]))} · 2024-12~25-03 {fmt(stats([t['R'] for t in learn(pre)]))}",
          f"- 복리: {acc_str(oos(pre))}", ""]
    L += ["## 48개 전체 (oos, 합계 순) — 표에서 1등을 골라 쓰면 착시. 고지용", "",
          "| N | 필터 | 청산 | 하루 최대 | oos | 앞 | 뒤 | 2024-12~25-03 | 3배 복리 | 기준 |", "|---|---|---|---|---|---|---|---|---|---|"]
    rows = sorted(res.items(), key=lambda kv: -sum(t["R"] for t in oos(kv[1])))
    for c, tr in rows:
        so = stats([t["R"] for t in oos(tr)])
        eq3, md3, _ = account(oos(tr), 3)
        L.append(f"| {c[0]} | {c[1]} | {c[2]} | {c[3]} | {so['n']}회 {so['wr']:.0%} {so['sum']:+.1f}R 낙폭 {so['dd']:+.1f} | "
                 f"{stats([t['R'] for t in front(tr)])['sum']:+.1f} | {stats([t['R'] for t in back(tr)])['sum']:+.1f} | "
                 f"{stats([t['R'] for t in learn(tr)])['sum']:+.1f} | {eq3 / 1e4:,.0f}만({md3:+.0%}) | {'○' if passes(so, oos(tr)) else ''} |")
    L += ["", "주의: ○ 는 '그 조합 하나만 봤을 때' 기준을 넘었다는 뜻. 48개 중에서 고른 것이므로 대표(워크포워드)와 새 날짜 전진 시험으로만 판정한다."]
    out = ROOT / "research" / "reports" / "aroon_lab.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    (ROOT / "research" / "dd").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(wf).to_csv(ROOT / "research" / "dd" / "aroon_lab_trades.csv", index=False, encoding="utf-8-sig")
    print(f"완료 → {out}")
    print("\n".join(L[:20]))


if __name__ == "__main__":
    main()
