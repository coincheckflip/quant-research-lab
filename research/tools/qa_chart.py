# -*- coding: utf-8 -*-
"""
qa_chart.py — 저녁 문답(트랙 Q)용 차트 그림. '그 시각까지' 만 그려서 사후 편향 없이 묻는다.

  python3 research/tools/qa_chart.py 2026-10-09 23:40            # KST 시각 (날짜도 KST)
  python3 research/tools/qa_chart.py 2026-10-09 23:40 --reveal   # 그 뒤 120분까지 같이 (채점·복기용)
  python3 research/tools/qa_chart.py 2026-10-09 23:40 --out research/qa/img/q.png

위 그림: 5분봉 — 전일 정규장 + 당일 그 시각까지 (VWAP, 전일 종가·당일 시가 선)
아래 그림: 1분봉 — 직전 90분 (VWAP)
가격은 달러. 제목에 KST 와 ET 둘 다.
"""
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

# 한글 글꼴: 있는 것 중 첫 번째 (PC 는 맑은 고딕, 클라우드는 Noto CJK)
_have = {f.name for f in font_manager.fontManager.ttflist}
for _nm in ("Malgun Gothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans CJK JP", "Noto Sans CJK HK", "Apple SD Gothic Neo"):
    if _nm in _have:
        plt.rcParams["font.family"] = _nm
        break
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[2]
ET, KST = ZoneInfo("America/New_York"), ZoneInfo("Asia/Seoul")


def load_1m():
    df = pd.read_csv(ROOT / "toss_data/soxl_lab/SOXL_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)   # 봉 시작 시각
    df["t"] = st
    df["d"] = st.dt.date
    df["m"] = st.dt.hour * 60 + st.dt.minute - 570
    return df[(df.m >= 0) & (df.m < 390)].sort_values("t").reset_index(drop=True)


def to5(x):
    g = x.m // 5
    out = x.groupby(g).agg(t=("t", "first"), m=("m", "first"), open=("open", "first"), high=("high", "max"),
                           low=("low", "min"), close=("close", "last"), volume=("volume", "sum"))
    return out.reset_index(drop=True)


def vwap(x):
    tp = (x.high + x.low + x.close) / 3
    return (tp * x.volume).cumsum() / x.volume.cumsum().clip(lower=1)


def candles(ax, x, width):
    up = x.close >= x.open
    col = np.where(up, "#d33", "#27c")        # 한국식: 상승 빨강 · 하락 파랑
    idx = np.arange(len(x))
    ax.vlines(idx, x.low, x.high, color=col, linewidth=0.8)
    ax.bar(idx, (x.close - x.open).abs().clip(lower=1e-3), bottom=np.minimum(x.open, x.close), width=width, color=col)


def kst_label(t):
    return t.astimezone(KST).strftime("%H:%M")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("date_kst")
    ap.add_argument("time_kst")
    ap.add_argument("--reveal", action="store_true", help="그 뒤 120분도 같이 그림(복기용)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    t_kst = datetime.strptime(a.date_kst + " " + a.time_kst, "%Y-%m-%d %H:%M").replace(tzinfo=KST)
    t_et = t_kst.astimezone(ET)
    df = load_1m()
    d = t_et.date()
    if d not in set(df.d):
        sys.exit(f"{d} (ET) 데이터 없음 — 수집기가 올린 마지막 날: {df.d.max()}")
    cut = t_et.replace(second=0, microsecond=0)
    today = df[(df.d == d) & (df.t < cut)]
    future = df[(df.d == d) & (df.t >= cut) & (df.t < cut + timedelta(minutes=120))] if a.reveal else df.iloc[0:0]
    prev_days = sorted(set(df.d[df.d < d]))
    prev = df[df.d == prev_days[-1]] if prev_days else df.iloc[0:0]
    if today.empty:
        sys.exit("그 시각 전에 당일 봉이 없음 (정규장 09:30 ET = KST 22:30/23:30 이후로)")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 9), gridspec_kw=dict(height_ratios=[3, 2]))
    # 위: 5분봉
    p5, t5, f5 = to5(prev), to5(today), to5(future)
    all5 = pd.concat([p5, t5, f5], ignore_index=True)
    candles(ax1, all5, 0.7)
    n_p, n_t = len(p5), len(t5)
    if n_t:
        vw = vwap(t5)
        ax1.plot(np.arange(n_p, n_p + n_t), vw, color="#e90", linewidth=1.2, label="당일 VWAP")
    if n_p:
        ax1.axhline(p5.close.iloc[-1], color="gray", linestyle="--", linewidth=0.8, label=f"전일 종가 {p5.close.iloc[-1]:.2f}")
        ax1.axvline(n_p - 0.5, color="black", linewidth=0.6)
    ax1.axhline(t5.open.iloc[0], color="#7a7", linestyle=":", linewidth=0.9, label=f"당일 시가 {t5.open.iloc[0]:.2f}")
    if a.reveal and len(f5):
        ax1.axvspan(n_p + n_t - 0.5, len(all5) - 0.5, color="yellow", alpha=0.15, label="그 뒤 120분")
    ticks = [i for i in range(len(all5)) if all5.m.iloc[i] % 60 == 0]
    ax1.set_xticks(ticks)
    ax1.set_xticklabels([kst_label(all5.t.iloc[i]) for i in ticks], fontsize=8)
    ax1.set_title(f"SOXL 5분봉 — {t_kst:%Y-%m-%d %H:%M} KST ({t_et:%m-%d %H:%M} ET) 까지   마지막 {today.close.iloc[-1]:.2f}$")
    ax1.legend(loc="upper left", fontsize=8)
    ax1.grid(alpha=0.25)
    # 아래: 1분봉 직전 90분
    t1 = today[today.t >= cut - timedelta(minutes=90)]
    f1 = future
    all1 = pd.concat([t1, f1], ignore_index=True)
    candles(ax2, all1, 0.6)
    vw_all = vwap(today)
    ax2.plot(np.arange(len(t1)), vw_all.iloc[-len(t1):], color="#e90", linewidth=1.2)
    if a.reveal and len(f1):
        ax2.axvspan(len(t1) - 0.5, len(all1) - 0.5, color="yellow", alpha=0.15)
    ticks = [i for i in range(len(all1)) if all1.m.iloc[i] % 15 == 0]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([kst_label(all1.t.iloc[i]) for i in ticks], fontsize=8)
    ax2.set_title("1분봉 — 직전 90분 (주황 = 당일 VWAP)")
    ax2.grid(alpha=0.25)
    for ax in (ax1, ax2):
        ax.tick_params(axis="y", labelsize=8)
    plt.tight_layout()
    out = Path(a.out) if a.out else ROOT / "research/qa/img" / f"{t_kst:%Y%m%d_%H%M}{'_reveal' if a.reveal else ''}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=110)
    print(out)


if __name__ == "__main__":
    main()
