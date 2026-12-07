# -*- coding: utf-8 -*-
"""bigmove_catalog.py — 트랙 M 0단계: 정규장 120분 안 종가 ±5% 구간 목록 + 시작 직전 조건표 (2026-10-11)
구간 찾기: 날마다 1분 종가에서 i 를 앞에서부터, 120분 안(같은 날)에 |c_j/c_i-1|>=5% 가 되는 가장 이른 j 를 찾고, 겹치지 않게 j+1 부터 이어 찾는다.
조건값은 모두 시작 시각 i 까지 알 수 있는 값. 비교 대상('평소') = 같은 날들의 30분 간격 격자 시각(10:00~14:30)의 같은 값.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
LAB = ROOT / "toss_data/soxl_lab"


def load1(sym):
    df = pd.read_csv(LAB / f"{sym}_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date
    df["m"] = st.dt.hour * 60 + st.dt.minute - 570
    df = df[(df.m >= 0) & (df.m < 390)].drop_duplicates(["d", "m"]).sort_values(["d", "m"])
    out = {}
    for d, x in df.groupby("d"):
        if len(x) < 330 or x.m.iloc[0] != 0:
            continue
        a = np.full((390, 5), np.nan)
        a[x.m.to_numpy(int)] = x[["open", "high", "low", "close", "volume"]].to_numpy(float)
        out[d] = pd.DataFrame(a, columns=["o", "h", "l", "c", "v"]).ffill()
    return out


def events():
    e = pd.read_csv(ROOT / "research/data_ext/earnings.csv")
    s = set()
    for _, r in e.iterrows():
        d = pd.Timestamp(r.reported_date).date()
        s.add((d, "pre" if "pre" in str(r.report_time) else "post", r.symbol))
    return s


def main():
    S = load1("SOXL")
    ref = {k: load1(k) for k in ("QQQ", "SOXX", "NVDA")}
    days = sorted(S)
    ev = events()
    ev_days = set()
    for d, t, sym in ev:
        if t == "pre":
            ev_days.add(d)
        else:
            nxt = [x for x in days if x > d]
            if nxt:
                ev_days.add(nxt[0])
    N = 20
    # 직전 20일 같은 시각 값 계산용
    def feats(di, i):
        d = days[di]
        x = S[d]
        c = x.c.to_numpy()
        f = {}
        pc = S[days[di - 1]].c.iloc[-1]
        f["gap"] = x.o.iloc[0] / pc - 1
        f["prev_ret"] = pc / S[days[di - 2]].c.iloc[-1] - 1 if di >= 2 else np.nan
        # 직전 30분 거래량 / 직전 20일 같은 시각
        lo = max(0, i - 30)
        v30 = x.v.iloc[lo:i + 1].sum()
        pv = [S[days[k]].v.iloc[lo:i + 1].sum() for k in range(di - N, di)]
        f["vol30_ratio"] = v30 / max(np.mean(pv), 1)
        # 첫 30분 폭 / 직전 20일 평균 (시작이 30분 이후일 때만)
        if i >= 30:
            w = (x.h.iloc[:30].max() - x.l.iloc[:30].min()) / x.o.iloc[0]
            pw = [(S[days[k]].h.iloc[:30].max() - S[days[k]].l.iloc[:30].min()) / S[days[k]].o.iloc[0] for k in range(di - N, di)]
            f["first30_ratio"] = w / np.mean(pw)
        else:
            f["first30_ratio"] = np.nan
        tp = (x.h.iloc[:i + 1] + x.l.iloc[:i + 1] + x.c.iloc[:i + 1]) / 3
        vw = (tp * x.v.iloc[:i + 1]).sum() / max(x.v.iloc[:i + 1].sum(), 1)
        f["vwap_dist"] = c[i] / vw - 1
        hi, lo_ = x.h.iloc[:i + 1].max(), x.l.iloc[:i + 1].min()
        f["day_pos"] = (c[i] - lo_) / (hi - lo_) if hi > lo_ else 0.5
        f["move_so_far"] = c[i] / x.o.iloc[0] - 1
        for k, R in ref.items():
            if d in R:
                r = R[d].c
                f[k + "_30m"] = r.iloc[i] / r.iloc[max(0, i - 30)] - 1
            else:
                f[k + "_30m"] = np.nan
        f["soxl_30m"] = c[i] / c[max(0, i - 30)] - 1
        f["event"] = int(d in ev_days)
        return f

    segs, base = [], []
    for di in range(N, len(days)):
        d = days[di]
        c = S[d].c.to_numpy()
        i = 0
        while i < 385:
            hit = None
            for j in range(i + 1, min(i + 121, 390)):
                if abs(c[j] / c[i] - 1) >= 0.05:
                    hit = j
                    break
            if hit is None:
                i += 1
                continue
            f = feats(di, i)
            f.update(d=d, start=i, end=hit, mins=hit - i, ret=c[hit] / c[i] - 1)
            segs.append(f)
            i = hit + 1
        for i in range(30, 301, 30):
            b = feats(di, i)
            b.update(d=d, start=i)
            base.append(b)
    G = pd.DataFrame(segs)
    B = pd.DataFrame(base)
    G.to_csv(ROOT / "research/dd/bigmove_segments.csv", index=False, encoding="utf-8-sig")
    nd = len(days) - N
    wk = nd / 5
    def kst(m):  # 서머타임(대략 3/8~11/1) KST = ET+13h, 아니면 +14h
        return m
    def hhmm(m):
        t = 570 + m
        return f"{t//60:02d}:{t%60:02d}"
    G["dir"] = np.where(G.ret > 0, "상승", "하락")
    G["zone"] = pd.cut(G.start, [-1, 29, 149, 389], labels=["개장30분", "오전(10:00~12:00)", "12:00~15:55 새벽구간"])
    L = ["# 큰 움직임 목록 (트랙 M 0단계)", "",
         f"정규장 1분 종가 기준 120분 안 ±5% 구간. 기간 {days[N]}~{days[-1]} 거래일 {nd}일({wk:.0f}주). 구간 {len(G)}개, 겹치지 않음. 파일 `research/dd/bigmove_segments.csv`.", "",
         f"- 주당 **{len(G)/wk:.2f}** 번, 큰 움직임이 있는 날 {G.d.nunique()}일({G.d.nunique()/nd:.0%}).",
         "", "## 방향·시간대", "", "| 구분 | 개수 | 주당 | 평균 크기 | 평균 걸린 분 |", "|---|---|---|---|---|"]
    for key in ("dir", "zone"):
        for k, g in G.groupby(key, observed=True):
            L.append(f"| {k} | {len(g)} | {len(g)/wk:.2f} | {g.ret.abs().mean():+.1%} | {g.mins.mean():.0f} |")
    G["half"] = np.where(G.d <= date(2025, 9, 30), "앞", "뒤")
    L += ["", "앞/뒤: " + ", ".join(f"{k} {len(g)}개" for k, g in G.groupby("half")), "",
          "## 시작 직전 조건: 큰 움직임 시작 vs 평소(10:00~14:30 30분 격자) — 중앙값(평균)", "",
          "| 조건 | 큰 움직임 시작 | 평소 | 상승 시작 | 하락 시작 |", "|---|---|---|---|---|"]
    names = {"gap": "갭 %", "prev_ret": "전일 수익률", "first30_ratio": "첫30분폭/20일평균", "vol30_ratio": "직전30분 거래량/20일 같은시각",
             "vwap_dist": "VWAP 대비 위치", "day_pos": "당일 고저 내 위치(0~1)", "soxl_30m": "SOXL 직전30분", "QQQ_30m": "QQQ 직전30분",
             "SOXX_30m": "SOXX 직전30분", "NVDA_30m": "NVDA 직전30분", "event": "실적반응일 비율"}
    pct = {"gap", "prev_ret", "vwap_dist", "soxl_30m", "QQQ_30m", "SOXX_30m", "NVDA_30m"}
    def fm(s, k):
        s = s.dropna()
        if not len(s):
            return "-"
        if k in pct:
            return f"{s.median():+.2%} ({s.mean():+.2%})"
        return f"{s.median():.2f} ({s.mean():.2f})"
    for k, nm in names.items():
        L.append(f"| {nm} | {fm(G[k], k)} | {fm(B[k], k)} | {fm(G[G.ret>0][k], k)} | {fm(G[G.ret<0][k], k)} |")
    # 절대값 크기 조건(방향 무관)
    L += ["", "### 방향 무관 크기 비교 (|값| 중앙값)", "", "| 조건 | 큰 움직임 | 평소 |", "|---|---|---|"]
    for k in ("gap", "prev_ret", "vwap_dist", "soxl_30m", "QQQ_30m", "NVDA_30m"):
        L.append(f"| |{names[k]}| | {G[k].abs().median():.2%} | {B[k].abs().median():.2%} |")
    # 사전 조건이 있을 때 큰 움직임 확률 (조건 → 격자 시각 기준 비율)
    L += ["", "## 조건별 '이후 120분 안 ±5% 도달' 비율 (격자 시각 기준 — 후보 문턱 탐색용)", ""]
    hit = []
    for di in range(N, len(days)):
        c = S[days[di]].c.to_numpy()
        for i in range(30, 301, 30):
            w = c[i + 1:min(i + 121, 390)]
            hit.append(int(len(w) > 0 and (np.abs(w / c[i] - 1) >= 0.05).any()))
    B["hit"] = hit
    L += [f"전체 격자 시각 {len(B)}개 중 {B.hit.mean():.1%} 가 이후 120분 안에 ±5% 도달.", "",
          "| 조건 | 해당 시각 수 | ±5% 도달률 |", "|---|---|---|"]
    conds = [("|갭|≥2%", B.gap.abs() >= 0.02), ("|직전30분|≥2%", B.soxl_30m.abs() >= 0.02), ("거래량≥2배", B.vol30_ratio >= 2),
             ("첫30분폭≥1.5배", B.first30_ratio >= 1.5), ("첫30분폭≤0.7배", B.first30_ratio <= 0.7), ("|VWAP 대비|≥1.5%", B.vwap_dist.abs() >= 0.015),
             ("실적반응일", B.event == 1), ("|전일수익률|≥5%", B.prev_ret.abs() >= 0.05), ("거래량≥2배 & |직전30분|≥2%", (B.vol30_ratio >= 2) & (B.soxl_30m.abs() >= 0.02))]
    for nm, m in conds:
        L.append(f"| {nm} | {int(m.sum())} | {B.hit[m].mean():.1%} |" if m.sum() else f"| {nm} | 0 | - |")
    L += ["", "## 구간 목록", "", "| 날(ET) | 시작 ET | 방향 | 크기 | 분 | 갭 | 직전30분 | 거래량비 | VWAP대비 |", "|---|---|---|---|---|---|---|---|---|"]
    for _, r in G.iterrows():
        L.append(f"| {r.d} | {hhmm(r.start)} | {r.dir} | {r.ret:+.1%} | {r.mins} | {r.gap:+.1%} | {r.soxl_30m:+.1%} | {r.vol30_ratio:.1f} | {r.vwap_dist:+.1%} |")
    (ROOT / "research/reports/bigmove_catalog.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L[:75]))


if __name__ == "__main__":
    main()
