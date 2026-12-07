# -*- coding: utf-8 -*-
"""
engine/touch_stats.py — 레벨 터치 통계 표 (v7, 사용자 요청 '눈으로 본 잘 맞는다 를 숫자로')
레벨: 세션 VWAP ± kσ (k=1,1.5,2,2.5, hl2 가중) 상단·하단, 1분 볼린저(200,2) 상한.
터치 = 그날 10:00 이후 그 레벨을 '처음' 닿은 1분봉(고가 ≥ 상단 / 저가 ≤ 하단). 날마다 레벨당 1번.
반응 = 터치 종가 기준 15·30분 뒤 종가가 레벨 안쪽(밴드→VWAP 방향, BB200 은 아래)으로 움직인 %.
  양수 = 반등(반전) 쪽, 음수 = 추종(돌파) 쪽. 비교군 = 같은 날 같은 시각 이후, 무작위 σ 배수(0.5~3, 균등)에서
  처음 닿은 터치(날마다 상단·하단 각 1번) — '아무 선'이나 그어도 이만큼 나오는지.
같은 분 이후 진입이므로 미래 정보 없음(터치 봉 종가 이후 값은 결과 측정에만 씀). 사용: python3 research/engine/touch_stats.py
"""
import math
import random
import sys
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import engine.data as ED   # noqa: E402
import engine.parts as P   # noqa: E402

COST = 0.08  # % 왕복


def first_touch(D, lvl, up, start=30):
    """lvl: 1분 배열. 처음 닿은 1분 위치(없으면 None)"""
    for j in range(start, len(D.m) - 31):
        if np.isnan(lvl[j]):
            continue
        if (up and D.h[j] >= lvl[j]) or (not up and D.l[j] <= lvl[j]):
            return j
    return None


def react(D, j, up, h):
    """터치 봉 종가 → h분 뒤 종가, 레벨 안쪽 방향이 양수 (%)"""
    c0 = D.c[j]
    if j + h >= len(D.c):
        return None
    mv = (D.c[j + h] / c0 - 1) * 100
    return -mv if up else mv


def main():
    random.seed(7)
    days = ED.build(end=date(2026, 9, 22), verbose=False)
    rows = {}
    ctrl = {15: [], 30: []}
    for D in days:
        L = P._lv(D)
        for k in (1.0, 1.5, 2.0, 2.5):
            for up in (True, False):
                lvl = L["vw"] + (k if up else -k) * L["sd"]
                lvl = np.where(L["sd"] > 0, lvl, np.nan)
                j = first_touch(D, lvl, up)
                if j is None:
                    continue
                for h in (15, 30):
                    r = react(D, j, up, h)
                    if r is not None:
                        rows.setdefault((f"VWAP{'+' if up else '-'}{k}σ", h), []).append((D.d, r))
        if len(sys.argv) > 1 and sys.argv[1] == "anchor":
            for an in ("PDH", "PDL", "WK"):
                La = P._lva(D, an)
                for k in (1.0, 1.5, 2.0):
                    for up in (True, False):
                        lvl = np.where(La["sd"] > 0, La["vw"] + (k if up else -k) * La["sd"], np.nan)
                        j = first_touch(D, lvl, up)
                        if j is None:
                            continue
                        for h in (15, 30):
                            r = react(D, j, up, h)
                            if r is not None:
                                rows.setdefault((f"AVWAP-{an}{'+' if up else '-'}{k}σ", h), []).append((D.d, r))
        j = first_touch(D, L["bbu"], True)
        if j is not None:
            for h in (15, 30):
                r = react(D, j, True, h)
                if r is not None:
                    rows.setdefault(("BB200 상한", h), []).append((D.d, r))
        for up in (True, False):
            u = random.uniform(0.5, 3.0)
            lvl = np.where(L["sd"] > 0, L["vw"] + (u if up else -u) * L["sd"], np.nan)
            j = first_touch(D, lvl, up)
            if j is not None:
                for h in (15, 30):
                    r = react(D, j, up, h)
                    if r is not None:
                        ctrl[h].append(r)
    oos0 = date(2025, 4, 1)

    def st(v):
        a = np.array(v)
        if len(a) == 0:
            return "0", "", "", ""
        t = a.mean() / (a.std(ddof=1) / math.sqrt(len(a))) if len(a) > 2 and a.std() > 0 else float("nan")
        return str(len(a)), f"{(a > 0).mean():.0%}", f"{a.mean():+.3f}%", f"{t:+.2f}"

    out = ["# 레벨 터치 통계 — 반응 = 레벨 안쪽(반전) 방향 % · 양수 = 반등, 음수 = 추종", "",
           f"날짜 {days[0].d} ~ {days[-1].d} · 레벨당 하루 첫 터치(10:00 이후) · 비교군 = 무작위 σ 배수 0.5~3 의 첫 터치 · 왕복 비용 {COST}% 와 비교", "",
           "| 레벨 | 반응 창 | 터치 수 | 반등 비율 | 평균 반응 | t | 비용 뺀 평균 | oos(2025-04~) 평균 | 앞·뒤 구분 없는 전기간 중앙값 |", "|---|---|---|---|---|---|---|---|---|"]
    for (name, h), v in sorted(rows.items(), key=lambda x: (x[0][1], x[0][0])):
        n, w, m, t = st([r for _, r in v])
        mm = np.mean([r for _, r in v])
        oo = [r for d, r in v if d >= oos0]
        out.append(f"| {name} | {h}분 | {n} | {w} | {m} | {t} | {mm - COST:+.3f}% | "
                   f"{(f'{np.mean(oo):+.3f}% ({len(oo)})' if oo else '')} | {np.median([r for _, r in v]):+.3f}% |")
    for h in (15, 30):
        n, w, m, t = st(ctrl[h])
        out.append(f"| **비교군(무작위 σ)** | {h}분 | {n} | {w} | {m} | {t} | {np.mean(ctrl[h]) - COST:+.3f}% | | {np.median(ctrl[h]):+.3f}% |")
    out += ["", "읽는 법: 레벨 행의 평균 반응이 비교군보다 뚜렷이 크고(t 와 oos 도 같은 방향) 비용 0.08% 를 넘으면 그 레벨은 '무작위 선보다 낫다'. "
            "비교군과 비슷하면 눈으로 본 '잘 맞는다' 는 맞은 터치만 기억한 착시일 가능성. 같은 날 레벨끼리 터치가 겹쳐 독립 표본이 아니다."]
    path = HERE.parent / "reports" / ("engine_touch_stats_v8_anchor.md" if len(sys.argv) > 1 and sys.argv[1] == "anchor" else "engine_touch_stats_v7.md")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
