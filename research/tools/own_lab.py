# -*- coding: utf-8 -*-
"""
own_lab.py — 자체 수식 진입 신호 1차 묶음 (트랙 L, 2026-10-09 사용자 요청: "남들이 다 쓰는 지표 말고 말이 되는 수식")

[결과 보기 전에 고정]  ← 숫자는 결과를 본 뒤 고치지 않는다. 바꾸려면 새 이름으로.
데이터: SOXL 1분봉 정규장(09:30~16:00 ET), 5분봉으로 묶음. 비용 왕복 0.08%. 같은 1분에 손절·익절 둘 다면 손절.
신호 봉 시작 10:00~14:25 ET (진입은 14:30 까지 — 모니터의 진입 마감과 같게). 하루 첫 신호 하나. 진입 = 신호 봉 끝(다음 분 시가).
청산 2종: X3 = 익절 3%·120분 / X5 = 익절 5%·120분. 둘 다 15:55 강제 청산. 손절 거리는 수식마다(1~2.5% 로 자름).
평가: 앞 기간(~2025-09) · 뒤 기간(2025-10~2026-09-22) · 최근(2026-09~). 앞에서 고르고 뒤에서 확인.

수식 (모두 '그 시각까지 알 수 있는 값'만)
L1 시간보정 이례이동 TNM: 오늘 시가→지금 수익률 ÷ (직전 20일 같은 시각의 |시가→그 시각 수익률| 평균).
    |TNM| ≥ 2.0 이 처음 되는 봉에서 그 방향 진입. 근거: 같은 시각 평소보다 2배 이상 간 날은 재료가 있는 날 → 이어간다.
    손절 = 진입가 대비 그날 시가 쪽으로 (시가까지 거리의 절반), 1~2.5% 로 자름.
L2 TNM 눌림: TNM ≥ 1.5 인 날, 그날 극값에서 (극값−시가)의 38~62% 되돌린 뒤 5분봉이 방향대로 마감(양봉·음봉)하면 진입.
    근거: 이례적인 날의 첫 깊은 눌림은 늦게 온 사람들의 진입 자리. 손절 = 눌림 저점(고점), 1~2.5%.
L3 시간보정 거래량 RVT: 오늘 누적 거래량 ÷ 직전 20일 같은 시각 누적 거래량 평균. RVT ≥ 1.8 이고 시가 대비 |수익률| ≥ 1.5% 가
    처음 되는 봉에서 그 방향. 근거: 평소보다 사람이 많이 몰린 방향 = 수급. 손절 = 직전 6봉(30분) 반대 극값, 1~2.5%.
L4 흡수 반전 ABS: 5분봉 흡수도 = (거래량 / 직전 12봉 평균) ÷ (봉 폭 / 직전 12봉 평균 폭). 그날 신저가(신고가)를 0.15% 안에서
    만든 봉이 흡수도 ≥ 2.0 이고 봉 위쪽 절반(아래쪽 절반)에서 마감 → 반대 방향(롱/숏). 근거: 많이 팔았는데 안 빠짐 = 큰손이 받는 중.
    손절 = 그 봉 저점(고점), 1~2.5%.
L5 오프닝 효율 OER: 09:30~10:00 순이동 ÷ 1분 이동 절대값 합(효율). 효율 ≥ 0.35 이고 |순이동| ≥ 1% 면 10:00 봉 끝(10:05)에 그 방향.
    근거: 출렁임 없이 한 방향으로 간 아침 = 주문이 한쪽으로 쏠림. 손절 = 첫 30분 반대 극값, 1~2.5%.
L6 갭 메우기 실패 GFF: |갭| ≥ 1.5%. 가격이 전일 종가 쪽으로 갭의 40% 이상 되돌린 뒤, 5분봉이 다시 갭 방향으로 마감하고
    그 봉 종가가 시가를 다시 넘으면(갭업 기준) 갭 방향 진입. 근거: 갭을 메우려다 실패 = 갭 방향 힘이 진짜. 손절 = 되돌림 극값, 1~2.5%.
L7 L1 + L3 동시: TNM ≥ 1.5 와 RVT ≥ 1.5 가 같은 방향으로 처음 함께 맞는 봉. (가격 이례 + 거래 이례)
"""
import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COST = 0.0008
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
T0, T1 = 30, 295          # 신호 봉 시작 10:00 ~ 14:25 ET (정규장 시작 후 분)
EOD = 385
EXITS = {"X3": (0.03, 120), "X5": (0.05, 120)}


def load():
    df = pd.read_csv(ROOT / "toss_data/soxl_lab/SOXL_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date
    df["m"] = st.dt.hour * 60 + st.dt.minute - 570
    df = df[(df.m >= 0) & (df.m < 390)].sort_values(["d", "m"])
    days = []
    for d, x in df.groupby("d"):
        if len(x) < 330 or x.m.iloc[0] != 0:
            continue
        m = x.m.to_numpy(int)
        o, h, l, c, v = (x[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
        g = m // 5
        ks = np.unique(g)
        b = {k: [] for k in ("m", "o", "h", "l", "c", "v")}
        for k in ks:
            s = np.flatnonzero(g == k)
            b["m"].append(int(k * 5)); b["o"].append(o[s[0]]); b["h"].append(h[s].max()); b["l"].append(l[s].min())
            b["c"].append(c[s[-1]]); b["v"].append(v[s].sum())
        days.append(dict(d=d, m=m, o=o, h=h, l=l, c=c, v=v, b={k: np.array(vv) for k, vv in b.items()}))
    return days


def profiles(days):
    """날마다 직전 20일의 '같은 5분봉 위치' 평균: |시가→봉 종가 수익률|, 누적 거래량"""
    nb = 78
    R = np.full((len(days), nb), np.nan)
    V = np.full((len(days), nb), np.nan)
    for i, x in enumerate(days):
        b = x["b"]
        k = (b["m"] // 5).astype(int)
        ok = k < nb
        R[i, k[ok]] = np.abs(b["c"][ok] / x["o"][0] - 1)
        V[i, k[ok]] = np.cumsum(b["v"])[ok]
    out = []
    for i in range(len(days)):
        if i < 20:
            out.append(None)
            continue
        out.append((np.nanmean(R[i - 20:i], axis=0), np.nanmean(V[i - 20:i], axis=0)))
    return out


def clip_sd(sd):
    return None if not np.isfinite(sd) or sd <= 0 else min(max(sd, 0.01), 0.025)


def sig_L1(x, pf, pc, thr=2.0):
    b, o0 = x["b"], x["o"][0]
    for i in range(len(b["m"])):
        if b["m"][i] < T0 or b["m"][i] > T1:
            continue
        k = b["m"][i] // 5
        r = b["c"][i] / o0 - 1
        base = pf[0][k]
        if base > 0 and abs(r) / base >= thr:
            s = 1 if r > 0 else -1
            return i, s, clip_sd(abs(r) / 2)
    return None


def sig_L2(x, pf, pc):
    b, o0 = x["b"], x["o"][0]
    active, s, ext = False, 0, None
    for i in range(len(b["m"])):
        k = b["m"][i] // 5
        r = b["c"][i] / o0 - 1
        base = pf[0][k]
        if not active and b["m"][i] <= T1 and base > 0 and abs(r) / base >= 1.5:
            active, s = True, (1 if r > 0 else -1)
            ext = b["h"][i] if s > 0 else b["l"][i]
            low_since = None
            continue
        if not active:
            continue
        if s > 0:
            ext = max(ext, b["h"][i])
        else:
            ext = min(ext, b["l"][i])
        span = s * (ext - o0)
        if span <= 0:
            continue
        retr = s * (ext - (b["l"][i] if s > 0 else b["h"][i])) / span
        pull = b["l"][i] if s > 0 else b["h"][i]
        low_since = pull if low_since is None else (min(low_since, pull) if s > 0 else max(low_since, pull))
        if b["m"][i] < T0 or b["m"][i] > T1:
            continue
        deep = s * (ext - low_since) / span
        if 0.38 <= deep <= 0.62 and s * (b["c"][i] - b["o"][i]) > 0:
            return i, s, clip_sd(s * (b["c"][i] - low_since) / b["c"][i])
    return None


def sig_L3(x, pf, pc, thr=1.8, mv=0.015):
    b, o0 = x["b"], x["o"][0]
    cv = np.cumsum(b["v"])
    for i in range(len(b["m"])):
        if b["m"][i] < T0 or b["m"][i] > T1:
            continue
        k = b["m"][i] // 5
        base = pf[1][k]
        r = b["c"][i] / o0 - 1
        if base > 0 and cv[i] / base >= thr and abs(r) >= mv:
            s = 1 if r > 0 else -1
            j0 = max(0, i - 5)
            ref = b["l"][j0:i + 1].min() if s > 0 else b["h"][j0:i + 1].max()
            return i, s, clip_sd(s * (b["c"][i] - ref) / b["c"][i])
    return None


def sig_L4(x, pf, pc):
    b = x["b"]
    for i in range(12, len(b["m"])):
        if b["m"][i] < T0 or b["m"][i] > T1:
            continue
        vr = b["v"][i] / max(b["v"][i - 12:i].mean(), 1)
        rg = b["h"][i] - b["l"][i]
        rr = rg / max((b["h"][i - 12:i] - b["l"][i - 12:i]).mean(), 1e-9)
        if rr <= 0:
            continue
        ab = vr / rr
        if ab < 2.0 or rg <= 0:
            continue
        lo_day, hi_day = b["l"][:i].min(), b["h"][:i].max()
        mid = (b["h"][i] + b["l"][i]) / 2
        if b["l"][i] <= lo_day * 1.0015 and b["c"][i] > mid:
            return i, 1, clip_sd((b["c"][i] - b["l"][i]) / b["c"][i])
        if b["h"][i] >= hi_day * 0.9985 and b["c"][i] < mid:
            return i, -1, clip_sd((b["h"][i] - b["c"][i]) / b["c"][i])
    return None


def sig_L5(x, pf, pc):
    m, c = x["m"], x["c"]
    s30 = np.flatnonzero(m < 30)
    if len(s30) < 25:
        return None
    seg = np.r_[x["o"][0], c[s30]]
    net = seg[-1] / seg[0] - 1
    eff = abs(seg[-1] - seg[0]) / max(np.abs(np.diff(seg)).sum(), 1e-9)
    if eff < 0.35 or abs(net) < 0.01:
        return None
    b = x["b"]
    i = int(np.flatnonzero(b["m"] == 30)[0]) if (b["m"] == 30).any() else None
    if i is None:
        return None
    s = 1 if net > 0 else -1
    i -= 1          # 09:55~10:00 봉 끝 = 10:00 진입 (첫 30분 정보만)
    ref = x["l"][s30].min() if s > 0 else x["h"][s30].max()
    return i, s, clip_sd(s * (seg[-1] - ref) / seg[-1])


def sig_L6(x, pf, pc):
    if not pc:
        return None
    b, o0 = x["b"], x["o"][0]
    gap = o0 / pc - 1
    if abs(gap) < 0.015:
        return None
    s = 1 if gap > 0 else -1
    fill = None
    for i in range(len(b["m"])):
        ext = b["l"][i] if s > 0 else b["h"][i]
        f = s * (o0 - ext) / (s * (o0 - pc))
        fill = f if fill is None else max(fill, f)
        if b["m"][i] < T0 or b["m"][i] > T1 or fill < 0.4:
            continue
        if s * (b["c"][i] - b["o"][i]) > 0 and s * (b["c"][i] - o0) > 0:
            lows = b["l"][:i + 1].min() if s > 0 else b["h"][:i + 1].max()
            return i, s, clip_sd(s * (b["c"][i] - lows) / b["c"][i])
    return None


def sig_L7(x, pf, pc):
    b, o0 = x["b"], x["o"][0]
    cv = np.cumsum(b["v"])
    for i in range(len(b["m"])):
        if b["m"][i] < T0 or b["m"][i] > T1:
            continue
        k = b["m"][i] // 5
        r = b["c"][i] / o0 - 1
        if pf[0][k] > 0 and pf[1][k] > 0 and abs(r) / pf[0][k] >= 1.5 and cv[i] / pf[1][k] >= 1.5:
            s = 1 if r > 0 else -1
            return i, s, clip_sd(abs(r) / 2)
    return None


SIGS = {"L1 시간보정 이례이동": sig_L1, "L2 이례일 첫 깊은 눌림": sig_L2, "L3 시간보정 거래량": sig_L3,
        "L4 흡수 반전": sig_L4, "L5 오프닝 효율": sig_L5, "L6 갭 메우기 실패": sig_L6, "L7 가격+거래 이례": sig_L7}


def trade(x, i, s, sd, tp, hold):
    b = x["b"]
    t_in = int(b["m"][i]) + 5
    m = x["m"]
    j = int(np.searchsorted(m, t_in))
    if j >= len(m) or sd is None:
        return None
    e = x["o"][j]
    stp, tgt = e * (1 - s * sd), e * (1 + s * tp)
    t_end = min(t_in + hold, EOD)
    px, k = None, j
    for k in range(j, len(m)):
        if m[k] >= t_end:
            px = x["o"][k]
            break
        if (x["l"][k] <= stp) if s > 0 else (x["h"][k] >= stp):
            px = stp if k == j else (min(x["o"][k], stp) if s > 0 else max(x["o"][k], stp))
            break
        if (x["h"][k] >= tgt) if s > 0 else (x["l"][k] <= tgt):
            px = tgt
            break
    if px is None:
        px = x["c"][k]
    ret = s * (px / e - 1) - COST
    return dict(d=x["d"], m_in=t_in, side=s, sd=sd, ret=ret, R=ret / sd)


def main():
    days = load()
    pfs = profiles(days)
    rows = []
    for idx, x in enumerate(days):
        if pfs[idx] is None:
            continue
        pc = days[idx - 1]["c"][-1] if idx > 0 else None
        for nm, fn in SIGS.items():
            sg = fn(x, pfs[idx], pc)
            if not sg:
                continue
            i, s, sd = sg
            for ex, (tp, hold) in EXITS.items():
                t = trade(x, i, s, sd, tp, hold)
                if t:
                    t.update(sig=nm, ex=ex)
                    rows.append(t)
    T = pd.DataFrame(rows)
    T.to_csv(ROOT / "research/dd/own_lab_trades.csv", index=False, encoding="utf-8-sig")
    L = ["# own_lab — 자체 수식 1차 묶음 (트랙 L)", "", "규칙은 파일 머리말(결과 보기 전에 고정). 비용 0.08%. 진입 14:30 ET 까지.", "",
         "| 수식 | 청산 | 앞 (~2025-09) | 뒤 (2025-10~2026-09-22) | 최근 9/1~ | 앞뒤 모두 + |", "|---|---|---|---|---|---|"]

    def cell(x):
        if len(x) == 0:
            return "0"
        return f"{len(x)}회 {(x.R > 0).mean():.0%} 평균 {x.R.mean():+.2f} 합 {x.R.sum():+.1f}R"
    for (nm, ex), g in T.groupby(["sig", "ex"]):
        a, b, c = g[g.d <= A_END], g[(g.d > A_END) & (g.d <= B_END)], g[g.d > date(2026, 8, 31)]
        ok = len(a) >= 20 and len(b) >= 20 and a.R.mean() > 0 and b.R.mean() > 0
        L.append(f"| {nm} | {ex} | {cell(a)} | {cell(b)} | {cell(c)} | {'**예**' if ok else ''} |")
    (ROOT / "research/reports/own_lab.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
