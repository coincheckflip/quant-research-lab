# -*- coding: utf-8 -*-
"""
n_r1.py — R1 아룬 재점검 (m033/m034). 2026-10-13. aroon_lab.py 의 load/prep/signals 를 그대로 가져다 쓴다(수정 없음).
[결과 보기 전에 고정]
기본 A0 = N25 · ema(50, 3봉 전 대비) · 손절 1% · 익절 3% · 120분 · 하루 1번 · 신호 봉 시작 10:00~15:00(aroon_lab 그대로) · 비용 0.08%.
A0m = A0 + 모니터 창(신호 봉 시작 ≤ 14:25 ET).
변형(새 이름, 3개): A1 = 손절 1.5%·익절 3%·120분 / A2 = 손절 = 직전 12개 5분봉 평균 폭(고-저)/종가 ×1.5 (0.7~2.0% 로 자름), 익절 = 손절 ×3, 120분 /
 A3 = ema 와 vwap 둘 다 맞을 때만, 손절 1%·익절 3%·120분·신호 ≤ 14:25.
예열 점검: 첫 날을 2025-03-25 로 시작(예열 3거래일)해서 prep 한 결과와 전체 기간 prep 결과의 매매 목록 비교.
기간: 학습 ~2025-03-31 / 앞 2025-04-01~09-30 / 뒤 2025-10-01~2026-09-22 / 새 2026-09-23~.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research" / "tools"))
import aroon_lab as AL

COST = 0.0008
P = dict(learn=(date(2000, 1, 1), date(2025, 3, 31)), front=(date(2025, 4, 1), date(2025, 9, 30)),
         back=(date(2025, 10, 1), date(2026, 9, 22)), new=(date(2026, 9, 23), date(2100, 1, 1)))


def sigs_for(x, variant):
    b = x["b"]
    n = 25
    flt = "ema" if variant != "A3" else "ema"
    base = AL.signals(x, n, flt)
    out = []
    for t_in, s, ref in base:
        i = int(np.flatnonzero(b["end"] == t_in - 1)[0])
        if variant in ("A0m", "A3") and b["m"][i] > 295:
            continue
        if variant == "A3" and s * (b["c"][i] - b["vw"][i]) <= 0:
            continue
        if variant == "A1":
            sl = 0.015
        elif variant == "A2":
            lo = max(0, i - 11)
            rng = np.mean((b["h"][lo:i + 1] - b["l"][lo:i + 1]) / b["c"][lo:i + 1])
            sl = min(max(1.5 * rng, 0.007), 0.02)
        else:
            sl = 0.01
        tp = 3 * sl if variant == "A2" else 0.03
        out.append((t_in, s, sl, tp))
    return out


def run_day(x, sigs, hold=120):
    o, h, l, c, m = x["o"], x["h"], x["l"], x["c"], x["m"]
    for t_in, s, sl, tp in sigs[:1]:
        if t_in > 360:
            continue
        j = int(np.searchsorted(m, t_in))
        if j >= len(m):
            continue
        e = o[j]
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
        # MAE (진입~청산), 손절 뒤 120분 안에 원래 방향 +3% 갔는지
        seg = slice(j, k + 1)
        mae = (np.min(l[seg]) / e - 1) if s > 0 else -(np.max(h[seg]) / e - 1)
        after = False
        if why == "손절":
            end2 = np.searchsorted(m, m[k] + 120)
            seg2 = slice(k, max(end2, k + 1))
            after = bool((np.max(h[seg2]) >= e * 1.03) if s > 0 else (np.min(l[seg2]) <= e * 0.97))
        return [dict(d=x["d"], mi=int(m[j]), mo=int(m[k]), side=s, sl=sl, ret=ret, why=why, mae=mae, after=after, e=e)]
    return []


def run(days, variant):
    tr = []
    for x in days:
        tr += run_day(x, sigs_for(x, variant))
    return pd.DataFrame(tr)


def per(df, k):
    a, b = P[k]
    return df[(df.d >= a) & (df.d <= b)] if len(df) else df


def streak(ret):
    # 최대 연패 수, 그 구간 4배 누적 손실 %
    best, bl, cur, cl = 0, 0.0, 0, 1.0
    for r in ret:
        if r <= 0:
            cur += 1; cl *= (1 + 4 * r)
            if cur > best or (cur == best and cl - 1 < bl):
                best, bl = cur, cl - 1
        else:
            cur, cl = 0, 1.0
    return best, bl


def fmt(df):
    if len(df) == 0:
        return "0회"
    r = df.ret.to_numpy()
    sn, sl = streak(r)
    return f"{len(r)}회 · 승률 {np.mean(r > 0):.0%} · {r.mean() * 100:+.2f}% · 최대연패 {sn}회({sl * 100:+.0f}%)"


def main():
    df = AL.load(ROOT / "toss_data/soxl_lab/SOXL_1m.csv")
    days = AL.prep(df)
    print("last day", days[-1]["d"], "n days", len(days))
    res = {}
    for v in ("A0", "A0m", "A1", "A2", "A3"):
        res[v] = run(days, v)
    L = {}
    for v, t in res.items():
        L[v] = " | ".join(f"{k} {fmt(per(t, k))}" for k in P)
        print(v, L[v])
    # 예열 점검
    warm = [x for x in AL.prep(df[df.d >= date(2025, 3, 25)])]
    tw = run(warm, "A0")
    tf = res["A0"][res["A0"].d >= date(2025, 4, 1)]
    twf = tw[tw.d >= date(2025, 4, 1)]
    mg = tf.merge(twf, on=["d", "mi"], how="outer", indicator=True, suffixes=("", "_w"))
    print("warm: full", len(tf), "warm", len(twf), "same", (mg._merge == "both").sum())
    print("warm mean", twf.ret.mean(), "full-from-0401", tf.ret.mean())
    # ② 월별 + 14일 창
    a0 = res["A0"]
    a0["ym"] = a0.d.map(lambda d: f"{d.year}-{d.month:02d}")
    mon = a0.groupby("ym").ret.agg(["count", "mean", "sum"])
    print(mon.to_string())
    alld = sorted({x["d"] for x in days})
    daily = a0.groupby("d").ret.sum().reindex(alld, fill_value=0.0)
    ev = daily[(daily.index >= date(2025, 4, 1)) & (daily.index <= date(2026, 9, 22))].to_numpy()
    nw = daily[daily.index >= date(2026, 9, 23)]
    ndays = len(nw); nsum = nw.sum()
    roll = np.array([ev[i:i + ndays].sum() for i in range(len(ev) - ndays + 1)])
    rng = np.random.default_rng(1)
    boot = np.array([rng.choice(ev, ndays).sum() for _ in range(20000)])
    print("new days", ndays, "sum", nsum, "rolling pct", (roll <= nsum).mean(), "boot pct", (boot <= nsum).mean(),
          "ev mean per day", ev.mean(), "roll p5", np.percentile(roll, 5), "boot p5", np.percentile(boot, 5))
    # ③ MAE / 털림
    rows = []
    for v in ("A0", "A1"):
        t = res[v]; t = t[t.d <= date(2026, 9, 22)]
        st = t[t.why == "손절"]
        early = ((st.mo - st.mi) <= 30).mean() if len(st) else 0
        rows.append((v, len(t), len(st), (t.why == "익절").mean(), (t.why == "손절").mean(), early, st.after.mean() if len(st) else 0))
    print(pd.DataFrame(rows, columns="v n stops tp_rate sl_rate stop_within30 after3pct".split()).to_string())
    for v in ("A0",):
        t = res[v]
        for k in ("front", "back", "new"):
            q = per(t, k); st = q[q.why == "손절"]
            print(k, "stop share", len(st) / max(1, len(q)), "within30", ((st.mo - st.mi) <= 30).mean() if len(st) else None, "after3%", st.after.mean() if len(st) else None,
                  "MAE med", q.mae.median(), "MAE p10", q.mae.quantile(0.1))
    # 방향별
    for k in ("front", "back", "new"):
        q = per(a0, k)
        print(k, "long", fmt(q[q.side > 0]), "short", fmt(q[q.side < 0]))
    pd.to_pickle((res, mon, L), ROOT / "research" / "dd" / "n_r1.pkl")


main()
