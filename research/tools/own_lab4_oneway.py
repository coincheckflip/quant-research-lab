# -*- coding: utf-8 -*-
"""
own_lab4_oneway.py — ★ 1순위 (2026-10-10 사용자): 원웨이 연속 큰 봉 잡기 + 길게 가져가는 청산

[결과 보기 전에 고정 — 2026-10-10] 숫자는 결과 본 뒤 고치지 않는다(바꾸려면 새 이름, 계열당 3번).
사용자 근거(그대로): "장 시작하고 크게 한방향으로 움직일땐 상승이면 5분봉 기준 양봉이 연달아, 하락일땐 반대로. 횡보할때랑 달리
 캔들의 등락률이 1퍼센트, 2퍼센트 크면 3퍼센트까지 … 연달아서 움직이는걸 잡아내야 한다. 저런게 나왔을때는 확실하게 잡고 수익을 길게."
추가(사용자): "새벽 1시 이후 진입하면 수익으로 전환될 때까진 안 팔고 버티는 것도 나쁘지 않다" → 손절 없는 버티기는 꼬리 위험이 커서
 (10/10 확인: 12시 이후 손절 없이 버티면 최악 −14%~−51%), 대신 '넓은 손절 + 시간 손절' 청산(XW)으로 같이 시험.

진입 (정규장 5분봉, 봉 몸통 = (종가−시가)/시가, 신호 봉 시작 09:40~14:25 ET, 진입 = 신호 봉 다음 분 시가, 하루 첫 신호 하나)
  L20  : 같은 색 5분봉 3개 연속, 각 |몸통| ≥ 0.7%, 3개 합 |몸통| ≥ 2.5%
  L20b : 같은 색 3개 연속, 각 |몸통| ≥ 직전 20일 같은 시각 평균 |몸통| × 1.5 이고 ≥ 0.4%, 합 ≥ 2.0%   (시간보정 — 횡보날 구분)
  L20c : 같은 색 2개 연속, 각 |몸통| ≥ 1.0%
손절(초기) 2.5% 고정(사용자: 손절 2~3% 가능). R = 수익률 ÷ 2.5%. 비용 0.08%. 같은 1분에 손절·익절 둘 다면 손절.
청산 5가지
  X3  : 익절 3% · 120분 (기존 기준)
  X5  : 익절 5% · 120분
  XR  : 반대 색 큰 봉 — 진입 뒤 완성된 5분봉이 반대 색이고 |몸통| ≥ 신호 연속봉 평균 |몸통| × 0.5 면 다음 분 시가에 청산. 없으면 15:55.
  XT  : 따라 올리는 손절 — 진입 뒤 완성된 5분봉마다 손절을 '직전 완성 봉 저점(롱)/고점(숏)' 로 올림(내리지는 않음, 초기 2.5% 보다 느슨해지지 않음). 15:55.
  XW  : 넓은 손절 2.5% 그대로 + 시간 손절 — 15:00 ET 에 본전(비용 포함) 미만이면 정리, 이상이면 15:55 까지 보유.
판정: 앞(~2025-09-30)·뒤(2025-10-01~2026-09-22) 둘 다 평균 R > 0 · 각 20회 이상. 최근 = 2026-09-01~.
원웨이 판별표: 신호가 켜진 날 중 '진입 뒤 장 마감까지 그 방향 +3% 이상' (진짜 원웨이) / '반대로 −2.5% 이상' (역방향) 비율, 신호 시각 분포.
"""
from datetime import date

import numpy as np
import pandas as pd

import own_lab as OL

SD0 = 0.025
T_START, T_LAST = 10, 295            # 신호 봉 시작 09:40 ~ 14:25 ET
COST = OL.COST


def body(b, i):
    return b["c"][i] / b["o"][i] - 1


def body_prof(days):
    """직전 20일 같은 5분봉 위치의 평균 |몸통|"""
    nb = 78
    B = np.full((len(days), nb), np.nan)
    for i, x in enumerate(days):
        b = x["b"]
        k = (b["m"] // 5).astype(int)
        ok = k < nb
        B[i, k[ok]] = np.abs(b["c"][ok] / b["o"][ok] - 1)
    return [None if i < 20 else np.nanmean(B[i - 20:i], axis=0) for i in range(len(days))]


def sig_run(x, n, each_abs, tot_abs, bp=None, mult=None, floor=None):
    b = x["b"]
    for i in range(n - 1, len(b["m"])):
        if b["m"][i] < T_START or b["m"][i] > T_LAST:
            continue
        bs = [body(b, j) for j in range(i - n + 1, i + 1)]
        s = 1 if bs[0] > 0 else -1
        if not all(v * s > 0 for v in bs):
            continue
        if bp is not None:
            ok = True
            for j, v in zip(range(i - n + 1, i + 1), bs):
                k = int(b["m"][j] // 5)
                ref = bp[k] if k < len(bp) else np.nan
                if not np.isfinite(ref) or abs(v) < max(ref * mult, floor):
                    ok = False
                    break
            if not ok:
                continue
        elif any(abs(v) < each_abs for v in bs):
            continue
        if sum(abs(v) for v in bs) < tot_abs:
            continue
        return i, s, float(np.mean(np.abs(bs)))
    return None


def sim(x, i, s, avgb, ex):
    """5분봉 i 끝에서 신호 → 다음 분 시가 진입. 1분봉으로 진행, 5분봉 완성 시점에 XR·XT 판단."""
    m, o, h, l, c = x["m"], x["o"], x["h"], x["l"], x["c"]
    t_in = int(x["b"]["m"][i]) + 5
    j = int(np.searchsorted(m, t_in))
    if j >= len(m):
        return None
    e = o[j]
    stp = e * (1 - s * SD0)
    tp = {"X3": 0.03, "X5": 0.05}.get(ex)
    tgt = e * (1 + s * tp) if tp else None
    t_end = min(t_in + 120, OL.EOD) if ex in ("X3", "X5") else OL.EOD
    px = None
    bar_o = None
    k = j
    for k in range(j, len(m)):
        if m[k] >= t_end:
            px = o[k]
            break
        if ex == "XW" and m[k] >= 330:                 # 15:00 ET
            if s * (o[k] / e - 1) - COST < 0:
                px = o[k]
                break
        hit_stop = (l[k] <= stp) if s > 0 else (h[k] >= stp)
        if hit_stop:
            px = (min(o[k], stp) if s > 0 else max(o[k], stp)) if k > j else stp
            break
        if tgt is not None and ((h[k] >= tgt) if s > 0 else (l[k] <= tgt)):
            px = tgt
            break
        # 5분봉 완성 시점 (이 분이 봉의 마지막 분)
        if m[k] % 5 == 0:
            bar_o = o[k]; bh, bl = h[k], l[k]
        else:
            if bar_o is None:
                bar_o = o[k]; bh, bl = h[k], l[k]
            bh, bl = max(bh, h[k]), min(bl, l[k])
        if m[k] % 5 == 4 and bar_o is not None:
            bb = c[k] / bar_o - 1
            if ex == "XR" and bb * s < 0 and abs(bb) >= avgb * 0.5:
                if k + 1 < len(m):
                    px = o[k + 1]
                    k = k + 1
                else:
                    px = c[k]
                break
            if ex == "XT":
                new = bl if s > 0 else bh
                stp = max(stp, new) if s > 0 else min(stp, new)
            bar_o = None
    if px is None:
        px = c[k]
    ret = s * (px / e - 1) - COST
    # 진입 뒤 장 마감까지 (원웨이 판별용)
    to_close = s * (c[-1] / e - 1)
    adv = max(((1 - l[j:].min() / e) if s > 0 else (h[j:].max() / e - 1)), 0)
    return dict(d=x["d"], m_in=t_in, side=s, ret=ret, R=ret / SD0, to_close=to_close, mae=adv)


SIGS = {
    "L20 3연속 각0.7% 합2.5%": lambda x, bp: sig_run(x, 3, 0.007, 0.025),
    "L20b 3연속 시간보정1.5배 합2%": lambda x, bp: None if bp is None else sig_run(x, 3, None, 0.02, bp, 1.5, 0.004),
    "L20c 2연속 각1%": lambda x, bp: sig_run(x, 2, 0.01, 0.02),
}
EXS = ["X3", "X5", "XR", "XT", "XW"]


def main():
    days = OL.load()
    bps = body_prof(days)
    rows = []
    for idx, x in enumerate(days):
        for nm, fn in SIGS.items():
            sg = fn(x, bps[idx])
            if not sg:
                continue
            i, s, avgb = sg
            for ex in EXS:
                t = sim(x, i, s, avgb, ex)
                if t:
                    t.update(sig=nm, ex=ex, sig_m=int(x["b"]["m"][i]))
                    rows.append(t)
    T = pd.DataFrame(rows)
    T.to_csv(OL.ROOT / "research/dd/own_lab4_oneway.csv", index=False, encoding="utf-8-sig")

    def cell(g):
        if len(g) == 0:
            return "0"
        return f"{len(g)}회 {(g.R > 0).mean():.0%} 평균 {g.R.mean():+.2f}R({g.ret.mean() * 100:+.2f}%) 합 {g.R.sum():+.1f}R"
    L = ["# own_lab4 — ★1순위 원웨이 연속 큰 봉 (L20 계열) × 길게 가져가는 청산", "",
         "규칙은 파일 머리말(결과 보기 전에 고정). 손절 2.5% = 1R, 비용 0.08%.", "",
         "| 수식 | 청산 | 앞 (~2025-09) | 뒤 (2025-10~2026-09-22) | 최근 9/1~ | 롱 / 숏 (전체) | 통과 |", "|---|---|---|---|---|---|---|"]
    for (nm, ex), g in T.groupby(["sig", "ex"], sort=False):
        a, b, c = g[g.d <= OL.A_END], g[(g.d > OL.A_END) & (g.d <= OL.B_END)], g[g.d > date(2026, 8, 31)]
        ok = len(a) >= 20 and len(b) >= 20 and a.R.mean() > 0 and b.R.mean() > 0
        ls = f"롱 {(g.side > 0).sum()}회 {g[g.side > 0].R.mean():+.2f} / 숏 {(g.side < 0).sum()}회 {g[g.side < 0].R.mean():+.2f}"
        L.append(f"| {nm} | {ex} | {cell(a)} | {cell(b)} | {cell(c)} | {ls} | {'**예**' if ok else ''} |")
    L += ["", "## 원웨이 판별표 (신호 켜진 날 기준, 청산과 무관)", "",
          "| 수식 | 신호 날 | 진짜 원웨이(진입→마감 그 방향 +3%↑) | 역방향(−2.5%↓) | 진입→마감 평균 | 신호 시각(ET) 중앙값 | 10:30 전 신호 비율 |", "|---|---|---|---|---|---|---|"]
    for nm, g in T[T.ex == "X3"].groupby("sig", sort=False):
        med = int(np.median(g.sig_m)) + 570
        L.append(f"| {nm} | {len(g)} | {(g.to_close >= 0.03).mean():.0%} | {(g.to_close <= -0.025).mean():.0%} | {g.to_close.mean() * 100:+.2f}% | "
                 f"{med // 60:02d}:{med % 60:02d} | {(g.sig_m < 60).mean():.0%} |")
    (OL.ROOT / "research/reports/own_lab4_oneway.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
