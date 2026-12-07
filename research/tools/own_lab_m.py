# -*- coding: utf-8 -*-
"""
own_lab_m.py — 트랙 M(큰 움직임)·N(새벽 진입) 1차 묶음. 규칙 숫자는 queue_m.md 그대로(결과 보기 전 고정, 2026-10-10). 0단계 표를 보고 추가한 건 이름 뒤 'x'.
데이터 5분봉(own_lab.load), 신호 = 5분봉 마감, 진입 = 다음 봉 시작 시가, 하루 첫 신호 하나. 비용 왕복 0.08%. 손절·익절 같은 1분이면 손절.
M 신호 봉 시작 09:35~14:25 ET(m 5~295). N 신호 봉 시작 12:00~14:25 ET(m 150~295). 손절 폭 1~3% 로 자름.
청산: EA 익절 2% / EB +2% 에서 절반, 나머지 '진입 후 최고 종가 −2%' 추적(절반 익절 뒤 본전 아래로 안 내림) / EC 익절 5% — 모두 손절·15:55.
      ND1 익절 1% / ND2 익절 2% — 손절·시간 손절(15:30 ET 에 본전 미만이면 정리)·15:55.
M1 OR 확장돌파: 09:30~09:45 범위, 09:45 이후 봉 종가가 범위 밖 0.3%+ 이고 봉 거래량 ≥ 직전20일 같은 봉 평균×2 → 방향. 손절=범위 반대 끝.
M2 갭 앤 고: |갭|≥2%, 첫 5분봉이 갭 방향·몸통≥1% → 09:35 진입. 손절=첫 봉 반대 끝.
M3 VWAP 이탈 재시험 실패: m≥90(11:00), 직전 12봉 종가가 모두 VWAP 위, 봉 종가가 VWAP −0.5% 아래 + 거래량≥1.5배 → 이후 첫 재시험(봉 고가가 VWAP −0.2% 이내 도달, VWAP 아래 마감)에서 숏. 대칭 롱. 손절=재시험 봉 고가(저가) ±0.2%.
M4 수축 뒤 확장: 직전 12봉 폭 ≤ 20일 같은 시각 12봉 폭 평균×0.5, 다음 봉 몸통≥0.8%·거래량≥2배·범위 밖 마감 → 방향. 손절=범위 반대 끝.
N1 점심 레인지 돌파: 12:00~13:00 범위, 13:00 이후 종가가 범위 밖 0.3%+. 손절=범위 반대 끝.
N2 오전 추세 눌림: 09:30→12:00 수익률 |≥2%|, 12:00 이후 봉 저가(고가)가 VWAP ±0.3% 안으로 왔고 추세 방향 마감(종가가 VWAP 추세 쪽). 손절=VWAP 반대쪽 1%.
N3 오전 과열 되돌림: |09:30→12:00|≥4%, 12:00~13:00 에 오전 극값 갱신 없음 → 13:00 에 반대 방향. 손절 2%.
N4 새벽 VWAP 붕괴: M3 와 같은 모양, 신호 12:00 이후만.
"""
import sys
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import own_lab as L0

ROOT = L0.ROOT
COST = 0.0008
EOD = 385
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
MAXI = 295


def clip(sd, lo=0.01, hi=0.03):
    return None if sd is None or not np.isfinite(sd) or sd <= 0 else min(max(sd, lo), hi)


def prep(days):
    nb = 78
    V = np.full((len(days), nb), np.nan)
    RG = np.full((len(days), nb), np.nan)
    for i, x in enumerate(days):
        b = x["b"]
        k = (b["m"] // 5).astype(int)
        ok = k < nb
        V[i, k[ok]] = b["v"][ok]
        for j in range(12, len(k)):
            if k[j] < nb:
                RG[i, k[j]] = (b["h"][j - 12:j].max() - b["l"][j - 12:j].min()) / b["c"][j - 1]
    out = []
    for i in range(len(days)):
        if i < 20:
            out.append(None)
            continue
        out.append(dict(v=np.nanmean(V[i - 20:i], axis=0), rg=np.nanmean(RG[i - 20:i], axis=0)))
    return out


def vwap_bars(x):
    tp = (x["h"] + x["l"] + x["c"]) / 3
    vw = np.cumsum(tp * x["v"]) / np.maximum(np.cumsum(x["v"]), 1)
    b = x["b"]
    idx = np.minimum(b["m"] + 4, len(vw) - 1)
    return vw[idx]


def bar_ok(b, i):
    return 5 <= b["m"][i] <= MAXI


def sig_M1(x, pr, pc, vw):
    b = x["b"]
    sel = b["m"] < 15
    if sel.sum() < 3:
        return None
    hi, lo = b["h"][sel].max(), b["l"][sel].min()
    for i in range(len(b["m"])):
        if b["m"][i] < 15 or b["m"][i] > MAXI:
            continue
        k = b["m"][i] // 5
        if not pr["v"][k] > 0 or b["v"][i] < 2 * pr["v"][k]:
            continue
        if b["c"][i] >= hi * 1.003:
            return i, 1, clip((b["c"][i] - lo) / b["c"][i])
        if b["c"][i] <= lo * 0.997:
            return i, -1, clip((hi - b["c"][i]) / b["c"][i])
    return None


def sig_M2(x, pr, pc, vw):
    if not pc:
        return None
    b = x["b"]
    gap = x["o"][0] / pc - 1
    if abs(gap) < 0.02:
        return None
    s = 1 if gap > 0 else -1
    body = s * (b["c"][0] - b["o"][0]) / b["o"][0]
    if body < 0.01:
        return None
    ref = b["l"][0] if s > 0 else b["h"][0]
    return 0, s, clip(s * (b["c"][0] - ref) / b["c"][0])


def sig_vwapfail(x, pr, vw, tmin):
    b = x["b"]
    n = len(b["m"])
    st = None  # (side)
    for i in range(12, n):
        m = b["m"][i]
        if m > MAXI:
            break
        k = m // 5
        if st is None:
            if m < tmin:
                continue
            prev_c, prev_v = b["c"][i - 12:i], vw[i - 12:i]
            volok = pr["v"][k] > 0 and b["v"][i] >= 1.5 * pr["v"][k]
            if (prev_c > prev_v).all() and b["c"][i] <= vw[i] * 0.995 and volok:
                st = -1
            elif (prev_c < prev_v).all() and b["c"][i] >= vw[i] * 1.005 and volok:
                st = 1
        else:
            if m < tmin:
                continue
            if st == -1:
                if b["c"][i] > vw[i]:
                    st = None
                elif b["h"][i] >= vw[i] * 0.998:
                    return i, -1, clip((b["h"][i] * 1.002 - b["c"][i]) / b["c"][i])
            else:
                if b["c"][i] < vw[i]:
                    st = None
                elif b["l"][i] <= vw[i] * 1.002:
                    return i, 1, clip((b["c"][i] - b["l"][i] * 0.998) / b["c"][i])
    return None


def sig_M3(x, pr, pc, vw):
    # 신호 시작 11:00 ET(m 90) 이후 이탈~재시험 (재시험 봉 시작 ≥ 90)
    return sig_vwapfail(x, pr, vw, 90)


def sig_N4(x, pr, pc, vw):
    return sig_vwapfail(x, pr, vw, 150)


def sig_M4(x, pr, pc, vw):
    b = x["b"]
    for i in range(12, len(b["m"])):
        m = b["m"][i]
        if m < 60 or m > MAXI:
            continue
        k = m // 5
        hi, lo = b["h"][i - 12:i].max(), b["l"][i - 12:i].min()
        w = (hi - lo) / b["c"][i - 1]
        if not pr["rg"][k] > 0 or w > 0.5 * pr["rg"][k]:
            continue
        if not pr["v"][k] > 0 or b["v"][i] < 2 * pr["v"][k]:
            continue
        body = (b["c"][i] - b["o"][i]) / b["o"][i]
        if body >= 0.008 and b["c"][i] > hi:
            return i, 1, clip((b["c"][i] - lo) / b["c"][i])
        if body <= -0.008 and b["c"][i] < lo:
            return i, -1, clip((hi - b["c"][i]) / b["c"][i])
    return None


def sig_N1(x, pr, pc, vw):
    b = x["b"]
    sel = (b["m"] >= 150) & (b["m"] < 210)
    if sel.sum() < 12:
        return None
    hi, lo = b["h"][sel].max(), b["l"][sel].min()
    for i in range(len(b["m"])):
        if b["m"][i] < 210 or b["m"][i] > MAXI:
            continue
        if b["c"][i] >= hi * 1.003:
            return i, 1, clip((b["c"][i] - lo) / b["c"][i])
        if b["c"][i] <= lo * 0.997:
            return i, -1, clip((hi - b["c"][i]) / b["c"][i])
    return None


def am_ret(x):
    b = x["b"]
    j = np.flatnonzero(b["m"] == 145)
    return (b["c"][j[0]] / x["o"][0] - 1) if len(j) else None


def sig_N2(x, pr, pc, vw):
    r = am_ret(x)
    if r is None or abs(r) < 0.02:
        return None
    s = 1 if r > 0 else -1
    b = x["b"]
    for i in range(len(b["m"])):
        if b["m"][i] < 150 or b["m"][i] > MAXI:
            continue
        near = (b["l"][i] <= vw[i] * 1.003) if s > 0 else (b["h"][i] >= vw[i] * 0.997)
        if near and s * (b["c"][i] - vw[i]) > 0 and s * (b["c"][i] - b["o"][i]) > 0:
            return i, s, clip((b["c"][i] - vw[i] * (1 - s * 0.01)) * s / b["c"][i])
    return None


def sig_N3(x, pr, pc, vw):
    r = am_ret(x)
    if r is None or abs(r) < 0.04:
        return None
    b = x["b"]
    am = b["m"] < 150
    lun = (b["m"] >= 150) & (b["m"] < 210)
    if lun.sum() < 12:
        return None
    up = r > 0
    new = b["h"][lun].max() > b["h"][am].max() if up else b["l"][lun].min() < b["l"][am].min()
    if new:
        return None
    i = int(np.flatnonzero(b["m"] == 205)[0])
    return i, (-1 if up else 1), 0.02


def sig_M5x(x, pr, pc, vw):
    # 사후 착시 위험: 중 (0단계 표: 거래량≥2배 & |직전30분|≥2% → 이후 ±5% 도달 55%). 직전 6봉 수익률 |≥2%|, 6봉 거래량합 ≥ 20일 같은 6봉 합×2 → 그 방향, 손절 2%.
    b = x["b"]
    for i in range(6, len(b["m"])):
        if b["m"][i] < 30 or b["m"][i] > MAXI:
            continue
        k = b["m"][i] // 5
        base = np.nansum(pr["v"][k - 6:k])
        r = b["c"][i] / b["o"][i - 5] - 1
        if base > 0 and abs(r) >= 0.02 and b["v"][i - 5:i + 1].sum() >= 2 * base:
            return i, (1 if r > 0 else -1), 0.02
    return None


def sig_M6x(x, pr, pc, vw, tmin=30):
    # 사후 착시 위험: 중 (0단계 표: 상승 구간은 당일 저점 근처·VWAP −1% 아래에서 시작). 당일 신저가(신고가) 0.3% 이내에서 마감 + VWAP 대비 ∓1.5% 밖 + 거래량 ≥1.5× → 반대 방향. 손절 2.5%.
    b = x["b"]
    for i in range(6, len(b["m"])):
        if b["m"][i] < tmin or b["m"][i] > MAXI:
            continue
        k = b["m"][i] // 5
        if not pr["v"][k] > 0 or b["v"][i] < 1.5 * pr["v"][k]:
            continue
        lo, hi = b["l"][:i + 1].min(), b["h"][:i + 1].max()
        d = b["c"][i] / vw[i] - 1
        if b["c"][i] <= lo * 1.003 and d <= -0.015:
            return i, 1, 0.025
        if b["c"][i] >= hi * 0.997 and d >= 0.015:
            return i, -1, 0.025
    return None


def sig_M7x(x, pr, pc, vw):
    # 사후 착시 위험: 높음 (0단계: |직전30분|≥1.5% 큰 움직임의 67% 가 반대로 감 → M5x 의 반대 방향, 같은 조건·손절 2%)
    r = sig_M5x(x, pr, pc, vw)
    return None if r is None else (r[0], -r[1], r[2])


def sig_N5x(x, pr, pc, vw):
    return sig_M6x(x, pr, pc, vw, tmin=150)


SIGS = {"M1 OR확장돌파": sig_M1, "M2 갭앤고": sig_M2, "M3 VWAP이탈재시험": sig_M3, "M4 수축후확장": sig_M4,
        "N1 점심레인지돌파": sig_N1, "N2 오전추세눌림": sig_N2, "N3 오전과열되돌림": sig_N3, "N4 새벽VWAP붕괴": sig_N4,
        "M5x 거래량동반이례이동": sig_M5x, "M6x 극단반전": sig_M6x, "N5x 새벽극단반전": sig_N5x, "M7x 이례이동 반대": sig_M7x}
EXITS_M = ["EA", "EB", "EC"]
EXITS_N = ["ND1", "ND2"]


def trade(x, i, s, sd, ex):
    if sd is None:
        return None
    b = x["b"]
    t_in = int(b["m"][i]) + 5
    m = x["m"]
    j = int(np.searchsorted(m, t_in))
    if j >= len(m) or t_in > 300:
        return None
    e = x["o"][j]
    stp = e * (1 - s * sd)
    tp = {"EA": 0.02, "EB": 0.02, "EC": 0.05, "ND1": 0.01, "ND2": 0.02}[ex]
    tgt = e * (1 + s * tp)
    tstop = ex.startswith("ND")
    half = False
    realized = 0.0
    best = e
    px = None
    for k in range(j, len(m)):
        o, h, l, c = x["o"][k], x["h"][k], x["l"][k], x["c"][k]
        if m[k] >= EOD:
            px = o
            break
        if tstop and m[k] >= 360 and s * (o / e - 1) < 0:
            px = o
            break
        hit_stop = (l <= stp) if s > 0 else (h >= stp)
        if hit_stop:
            px = stp if k == j else (min(o, stp) if s > 0 else max(o, stp))
            break
        hit_tp = (h >= tgt) if s > 0 else (l <= tgt)
        if ex == "EB":
            if not half and hit_tp:
                half = True
                realized = 0.5 * tp
                stp = e  # 본전 아래로 안 내림
            if half:
                best = max(best, c) if s > 0 else min(best, c)
                trail = best * (1 - s * 0.02)
                stp = max(stp, trail) if s > 0 else min(stp, trail)
        elif hit_tp:
            px = tgt
            break
    if px is None:
        px = x["c"][-1]
    if ex == "EB" and half:
        ret = realized + 0.5 * s * (px / e - 1) - COST
    elif ex == "EB":
        ret = s * (px / e - 1) - COST
    else:
        ret = s * (px / e - 1) - COST
    return dict(d=x["d"], m_in=t_in, side=s, sd=sd, ret=ret)


def run():
    days = L0.load()
    prs = prep(days)
    rows = []
    for idx, x in enumerate(days):
        if prs[idx] is None:
            continue
        pc = days[idx - 1]["c"][-1]
        vw = vwap_bars(x)
        for nm, fn in SIGS.items():
            sg = fn(x, prs[idx], pc, vw)
            if not sg:
                continue
            i, s, sd = sg
            for ex in (EXITS_M if nm[0] == "M" else EXITS_N):
                t = trade(x, i, s, sd, ex)
                if t:
                    t.update(sig=nm, ex=ex)
                    rows.append(t)
    T = pd.DataFrame(rows)
    T["ret_pct"] = T.ret * 100
    T.to_csv(ROOT / "research/dd/own_lab_m_trades.csv", index=False, encoding="utf-8-sig")
    return days, T


def cell(g, wk=None):
    if len(g) == 0:
        return "0"
    s = f"{len(g)}회 {(g.ret > 0).mean():.0%} 평균 {g.ret_pct.mean():+.2f}% 합 {g.ret_pct.sum():+.0f}%"
    if wk:
        s += f" (주 {len(g)/wk:.2f})"
    return s


def main():
    days, T = run()
    ds = [x["d"] for x in days[20:]]
    wA = sum(1 for d in ds if d <= A_END) / 5
    wB = sum(1 for d in ds if A_END < d <= B_END) / 5
    Lns = ["| 규칙 | 청산 | 앞 (~2025-09) | 뒤 (2025-10~2026-09-22) | 새 (2026-09-23~) | 롱 평균(앞/뒤) | 숏 평균(앞/뒤) | 후보 | 목표선 |", "|---|---|---|---|---|---|---|---|---|"]
    for (nm, ex), g in T.groupby(["sig", "ex"]):
        a, b, c = g[g.d <= A_END], g[(g.d > A_END) & (g.d <= B_END)], g[g.d > B_END]
        ok = len(a) >= 20 and len(b) >= 20 and a.ret_pct.mean() > 0 and b.ret_pct.mean() > 0
        goal = ok and a.ret_pct.mean() >= 1 and b.ret_pct.mean() >= 1
        def sm(s):
            return " / ".join(f"{q.ret_pct.mean():+.2f}%({len(q)})" if len(q) else "-" for q in (a[a.side == s], b[b.side == s]))
        Lns.append(f"| {nm} | {ex} | {cell(a, wA)} | {cell(b, wB)} | {cell(c)} | {sm(1)} | {sm(-1)} | {'**예**' if ok else ''} | {'**예**' if goal else ''} |")
    cases = [date(2026, 10, 2), date(2026, 10, 8), date(2026, 10, 9)]
    Lns += ["", "## 사례 3개 날 (신호가 떴나 / 결과 %)", ""]
    for d in cases:
        g = T[T.d == d]
        Lns.append(f"- {d}: " + ("신호 없음" if not len(g) else "; ".join(f"{r.sig}/{r.ex} {'롱' if r.side>0 else '숏'} {r.ret_pct:+.2f}%" for r in g.itertuples())))
    txt = "\n".join(Lns)
    (ROOT / "research/reports/own_lab_m.md").write_text("# own_lab_m 결과 (트랙 M·N)\n\n" + txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
