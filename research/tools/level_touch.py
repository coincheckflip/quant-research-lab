# -*- coding: utf-8 -*-
"""
level_touch.py — 운영자 키움 차트 수평선 8개를 1분봉 위에 다시 그리고, '닿았을 때 어떻게 됐나'를 전부 센다 (2026-10-07)

선 (키움 수식 그대로, 하루 = 미국 동부 04:00 ~ 다음 날 04:00 · 한국 17:00 기준. 10/05 값으로 차트와 소수점까지 일치 확인)
  관문1 = 2P − 전일저      관문2 = P + 전일고 − 전일저      관문3 = P + 2·전일고 − 2·전일저      끝판왕 = P + 3·전일고 − 3·전일저
     (P = (전일 고+저+종)/3)
  절대값half = (오늘 고 + 오늘 저)/2
  고 = max(오늘 고, 전일 고), 저 = min(오늘 저, 전일 저) →  니위(위쪽 검정) = 76.4%, 니바닥(아래쪽 검정) = 61.8%, 태초마을 = 50%
  '오늘 고·저' 는 직전 1분봉까지의 값만 쓴다(미래 정보 없음).

터치
  직전 분 종가가 선 위에 있으면 '위에서 닿음(지지 시험)', 아래면 '아래에서 닿음(저항 시험)'.
  그 분의 저가(위에서)/고가(아래에서)가 선 ±TOL 안까지 오면 터치. 같은 선은 한 번 닿은 뒤 REARM 이상 멀어져야 다시 센다.

닿은 뒤 기록 (닿은 분 종가부터, 최대 HORIZON 분)
  돌파 = 선 너머로 BREAK 이상 먼저 감 / 반대로 꺾임 X = 원래 쪽으로 X 이상 먼저 감 (X = 0.5·1·2%)
  15·30·60분 안에 '반대로 꺾이는 쪽' 최대 이동(MFE)과 '돌파 쪽' 최대 이동(MAE)
  다음 목적지 = 닿은 뒤 처음 닿은 '다른' 선 (HORIZON 안)
비교 기준: 날마다 그날 시가 ±0.5~4% 무작위 가격 8개(고정 씨앗)를 같은 방식으로 센 '무작위 선'.

사용 (SOXL_cloud 폴더에서, 토큰 안 씀):  python research/tools/level_touch.py
결과: research/reports/level_touch.md (요약 표) · research/dd/level_touch_events.csv (터치 하나하나)
"""
import argparse
import random
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TOL, REARM, BREAK, HORIZON = 0.0005, 0.003, 0.003, 120
BOUNCES = (0.005, 0.01, 0.02)
LINES = ["관문1", "관문2", "관문3", "끝판왕", "half", "니위", "니바닥", "태초마을"]
SESS = [("프리", 4 * 60, 9 * 60 + 30), ("정규", 9 * 60 + 30, 16 * 60), ("애프터", 16 * 60, 20 * 60), ("야간", 20 * 60, 28 * 60)]


def load(path):
    df = pd.read_csv(path, usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    end = pd.to_datetime(df["ts_utc"], utc=True).dt.tz_convert("America/New_York")
    start = end - pd.Timedelta(minutes=1)            # 토스 봉 시각 = 끝나는 시각
    kday = (start - pd.Timedelta(hours=4)).dt.date    # 키움 하루: 04:00 ET 시작
    mins = ((start - pd.Timedelta(hours=4)).dt.hour * 60 + (start - pd.Timedelta(hours=4)).dt.minute + 240)
    df = df.assign(start=start, kday=kday, m=mins.astype(int))   # m: 04:00=240 … 다음 날 03:59=1679
    return df.sort_values("start").reset_index(drop=True)


def sess_of(m):
    for name, a, b in SESS:
        if a <= m < b:
            return name
    return "야간"


def day_levels(o, h, l, ph, pl, pc):
    """분 단위 선 배열 (n, 8). 오늘 고저는 직전 분까지."""
    n = len(o)
    P = (ph + pl + pc) / 3
    rh = np.maximum.accumulate(h)
    rl = np.minimum.accumulate(l)
    dh = np.concatenate([[o[0]], rh[:-1]])            # 직전 분까지 (첫 분은 시가)
    dl = np.concatenate([[o[0]], rl[:-1]])
    hi, lo = np.maximum(dh, ph), np.minimum(dl, pl)
    L = np.empty((n, 8))
    L[:, 0], L[:, 1], L[:, 2], L[:, 3] = 2 * P - pl, P + ph - pl, P + 2 * ph - 2 * pl, P + 3 * ph - 3 * pl
    L[:, 4] = (dh + dl) / 2
    L[:, 5] = (hi * 76.4 + lo * 23.6) / 100
    L[:, 6] = (hi * 61.8 + lo * 38.2) / 100
    L[:, 7] = (hi + lo) / 2
    return L


def scan(names, L, o, h, l, c, m, day, rows):
    n, k = L.shape
    armed_side = [None] * k                            # 다시 셀 수 있는 상태인지
    count_today = [0] * k
    for i in range(1, n):
        for j in range(k):
            lv = L[i, j]
            if not np.isfinite(lv) or lv <= 0:
                continue
            side = 1 if c[i - 1] > lv else -1          # 1 = 위에서 내려옴(지지 시험)
            if armed_side[j] is None:
                if abs(c[i - 1] / lv - 1) >= REARM:
                    armed_side[j] = True
                else:
                    continue
            touched = (l[i] <= lv * (1 + TOL)) if side > 0 else (h[i] >= lv * (1 - TOL))
            if not touched:
                continue
            armed_side[j] = None
            count_today[j] += 1
            e = min(n, i + 1 + HORIZON)
            hh, ll, cc = h[i + 1:e], l[i + 1:e], c[i + 1:e]
            rec = dict(day=day, m=int(m[i]), 시간대=sess_of(int(m[i])), 선=names[j], 방향="위에서(지지)" if side > 0 else "아래에서(저항)",
                       그날몇번째=count_today[j], 선값=round(lv, 4))
            if len(cc) == 0:
                continue
            away = (hh / lv - 1) if side > 0 else (1 - ll / lv)        # 반대로 꺾이는 쪽 (+)
            thru = (1 - ll / lv) if side > 0 else (hh / lv - 1)        # 돌파 쪽 (+)
            tb = int(np.argmax(thru >= BREAK)) if (thru >= BREAK).any() else 10 ** 6
            for x in BOUNCES:
                tx = int(np.argmax(away >= x)) if (away >= x).any() else 10 ** 6
                res = "반등" if tx < tb else ("돌파" if tb < tx else "없음")
                if tx == tb and tx < 10 ** 6:
                    res = "같은분"
                rec[f"결과_{int(x * 1000) / 10}%"] = res
                rec[f"분_{int(x * 1000) / 10}%"] = tx + 1 if tx < 10 ** 6 else None
            rec["돌파까지분"] = tb + 1 if tb < 10 ** 6 else None
            for w in (15, 30, 60):
                rec[f"반대최대{w}"] = round(float(away[:w].max()) * 100, 3)
                rec[f"돌파최대{w}"] = round(float(thru[:w].max()) * 100, 3)
            nxt = None
            for q in range(i + 1, e):
                for j2 in range(k):
                    if j2 != j and np.isfinite(L[q, j2]) and l[q] <= L[q, j2] <= h[q]:
                        nxt = names[j2]
                        break
                if nxt:
                    break
            rec["다음선"] = nxt or "-"
            rows.append(rec)


def summarize(ev, title):
    out = [f"### {title}", "",
           "| 선 | 방향 | 터치 | 돌파 먼저 | 반등 0.5% 먼저 | 반등 1% 먼저 | 반등 2% 먼저 | 30분 반대 최대(중앙값) | 30분 돌파 최대(중앙값) | 반등 0.5% 걸린 분(중앙값) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for (ln, dr), g in ev.groupby(["선", "방향"], sort=False):
        n = len(g)
        f = lambda col, v: f"{(g[col] == v).mean():.0%}"
        out.append(f"| {ln} | {dr} | {n} | {f('결과_0.5%', '돌파')} | {f('결과_0.5%', '반등')} | {f('결과_1.0%', '반등')} | {f('결과_2.0%', '반등')} | "
                   f"{g['반대최대30'].median():.2f}% | {g['돌파최대30'].median():.2f}% | {g['분_0.5%'].median():.0f} |")
    return out + [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(ROOT / "toss_data" / "soxl_lab" / "SOXL_1m.csv"))
    ap.add_argument("--start", default="2024-10-07")
    a = ap.parse_args()
    df = load(a.csv)
    days = sorted(df["kday"].unique())
    g = {d: x for d, x in df.groupby("kday")}
    rows, rnd_rows = [], []
    rng = random.Random(7)
    prev = None
    for d in days:
        x = g[d]
        if len(x) < 300:                               # 거의 빈 날(휴장 등) 건너뜀, 전일 값으로도 안 씀
            continue
        if prev is not None and str(d) >= a.start:
            ph, pl, pc = prev
            o, h, l, c, m = (x[k].to_numpy(float) for k in ("open", "high", "low", "close", "m"))
            scan(LINES, day_levels(o, h, l, ph, pl, pc), o, h, l, c, m, str(d), rows)
            R = np.array([[o[0] * (1 + rng.choice((-1, 1)) * rng.uniform(0.005, 0.04)) for _ in range(8)]] * len(o))
            scan([f"무작위{q}" for q in range(8)], R, o, h, l, c, m, str(d), rnd_rows)
        prev = (x["high"].max(), x["low"].min(), x["close"].iloc[-1])
    ev, rv = pd.DataFrame(rows), pd.DataFrame(rnd_rows)
    rv["선"] = "무작위 선"
    (ROOT / "research" / "dd").mkdir(parents=True, exist_ok=True)
    ev.to_csv(ROOT / "research" / "dd" / "level_touch_events.csv", index=False, encoding="utf-8-sig")
    L = [f"# 키움 수평선 터치 통계 ({ev['day'].min()} ~ {ev['day'].max()}, {ev['day'].nunique()}일)", "",
         f"하루 = 미국 동부 04:00~다음 날 04:00(한국 17:00 기준, 프리·정규·애프터·야간 포함). 터치 = 선 ±{TOL:.2%} 안, 다시 세려면 {REARM:.1%} 이상 멀어져야 함.",
         f"돌파 = 선 너머 {BREAK:.1%} 이상 / 반등 X = 원래 쪽으로 X 이상, 둘 중 먼저 온 것 (최대 {HORIZON}분). 오늘 고·저는 직전 분까지.",
         "**무작위 선과 비교해서 읽기** — 무작위 가격에서도 반등 0.5% 는 자주 나온다. 키움 선이 무작위보다 확실히 높아야 '진짜 지지·저항'.", ""]
    L += summarize(pd.concat([ev, rv.assign(선="무작위 선")]), "전체 (모든 시간대)")
    for s, _, _ in SESS:
        e2, r2 = ev[ev["시간대"] == s], rv[rv["시간대"] == s]
        if len(e2):
            L += summarize(pd.concat([e2, r2.assign(선="무작위 선")]), f"시간대: {s}")
    L += ["### 그날 몇 번째 터치인지 (전체 선 합침)", "", "| 몇 번째 | 터치 | 돌파 먼저 | 반등 0.5% 먼저 | 반등 1% 먼저 |", "|---|---|---|---|---|"]
    for k_, g2 in ev.groupby(ev["그날몇번째"].clip(upper=4)):
        L.append(f"| {'4+' if k_ == 4 else k_} | {len(g2)} | {(g2['결과_0.5%'] == '돌파').mean():.0%} | {(g2['결과_0.5%'] == '반등').mean():.0%} | {(g2['결과_1.0%'] == '반등').mean():.0%} |")
    L += ["", "### 닿은 뒤 다음에 처음 닿은 선 (행 = 닿은 선, %)", ""]
    tab = pd.crosstab(ev["선"], ev["다음선"], normalize="index").mul(100).round(0)
    L += ["| 선 | " + " | ".join(tab.columns) + " |", "|---" * (len(tab.columns) + 1) + "|"]
    for ln, r in tab.iterrows():
        L.append(f"| {ln} | " + " | ".join(f"{v:.0f}" for v in r) + " |")
    out = ROOT / "research" / "reports" / "level_touch.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"터치 {len(ev):,}건 (무작위 {len(rv):,}건) → {out}")


if __name__ == "__main__":
    main()
