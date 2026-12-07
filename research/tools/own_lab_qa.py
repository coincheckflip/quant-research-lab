# -*- coding: utf-8 -*-
"""
own_lab_qa.py — 트랙 Q: 사용자 문답 근거를 옮긴 수식 (Q1, Q2, …). 평가·청산·비용·진입 마감은 own_lab.py 와 같다.
절차는 research/qa/README.md. 수식마다 아래 형식으로 머리말에 적고(결과 보기 전에 고정) SIGS 에 등록한다.

  Qn  이름 — 출처: answers.csv YYYY-MM-DD HH:MM (사용자 근거 그대로: "...")
      조건: ① ... ② ... ③ ...   숫자: ...   손절: ...
      빼 보기(ablation): 조건마다 하나씩 뺀 변형을 자동으로 돌린다 (Qn-①, Qn-② …) — 통과 판정에는 안 쓰고 '어느 조건이 핵심인지' 보고용.

실행: python3 research/tools/own_lab_qa.py   → research/reports/own_lab_qa.md
"""
from datetime import date

import numpy as np
import pandas as pd

import own_lab as OL

# ── 수식 ─────────────────────────────────────────────────────────────
# 반환: (신호 5분봉 인덱스 i, 방향 s(+1/−1), 손절 거리 sd) 또는 None.  x = OL.load() 의 하루, ctx = dict(pf=프로파일, prev=전날)
# 조건은 cond(x, ctx, i) 처럼 함수로 나눠서 ABLATE 에 이름을 적으면 하나씩 빼서 돌려 준다.

SIGS = {}        # {"Q1 이름": (sig_fn, [조건 이름들])}


def register(name, conds):
    """conds: [(조건이름, 함수)] — 함수는 (x, ctx, i) → bool. 신호 = 모든 조건 참인 첫 봉, 방향·손절은 side_sd(x, ctx, i)."""
    def deco(side_sd):
        def make(skip=None):
            def sig(x, ctx):
                b = x["b"]
                for i in range(len(b["m"])):
                    if b["m"][i] < OL.T0 or b["m"][i] > OL.T1:
                        continue
                    if all(fn(x, ctx, i) for nm, fn in conds if nm != skip):
                        r = side_sd(x, ctx, i)
                        if r:
                            s, sd = r
                            return i, s, OL.clip_sd(sd)
                return None
            return sig
        SIGS[name] = (make(None), [(nm, make(nm)) for nm, _ in conds])
        return side_sd
    return deco


# ── 2026-10-11 세션 (대상 장 10/9 ET) — 숫자는 결과 보기 전에 고정 ──────────────
# Q1  개장 털기 뒤 방향 — 출처: answers.csv 2026-10-09 22:40 (사용자 근거 그대로:
#     "몇주간 지켜본결과 장시작하고 한쪽으로 방향이 나오기 전에 이미 위아래로 크게 털고나서 움직이는걸 너무 많이봤어서야")
#     해석(내 것): '크게 턴다' = 시가 대비 위·아래 둘 다 1.5% 이상 찍음. 그 뒤 5분봉 종가가 그때까지(직전 봉까지)의
#     당일 고가 위 / 저가 아래로 마감하면 그 방향. 숫자: 털기 폭 1.5%. 손절: 진입가 ↔ 당일 레인지 중간값 거리(1~2.5% 자름).
#     조건 ①위로 털기 ②아래로 털기 (방향=레인지 돌파는 side 함수 안, 빼기 대상 아님)
Q1_SHAKE = 0.015


def _hi_lo_before(x, i):
    b = x["b"]
    return b["h"][:i].max(), b["l"][:i].min()


@register("Q1 개장 털기 뒤 방향", [
    ("①위로 털기(시가+1.5%)", lambda x, c, i: i > 0 and _hi_lo_before(x, i)[0] >= x["o"][0] * (1 + Q1_SHAKE)),
    ("②아래로 털기(시가-1.5%)", lambda x, c, i: i > 0 and _hi_lo_before(x, i)[1] <= x["o"][0] * (1 - Q1_SHAKE)),
])
def q1_side(x, ctx, i):
    if i == 0:
        return None
    b = x["b"]
    hi, lo = _hi_lo_before(x, i)
    cl = b["c"][i]
    mid = (hi + lo) / 2
    if cl > hi:
        return 1, (cl - mid) / cl
    if cl < lo:
        return -1, (mid - cl) / cl
    return None


# Q2  말아올린 아랫꼬리 롱 — 출처: answers.csv 2026-10-09 23:15 (사용자 근거 그대로 일부:
#     "연속으로 나온 음봉들은 크기들이 확연히 줄지? 그 뒤에 아랫꼬리를 단 캔들이 있다고 해도 강한 반등신호로 보기엔
#      꼬리랑 몸통의 비율이 너무 별로야 완전 다 말아올린 꼬리라면 롱 진입을 고려했겠지만")
#     해석(내 것): 5분봉. ①직전 3봉 연속 음봉 ②그 3봉 몸통이 갈수록 작아짐 ③지금 봉 아랫꼬리 ≥ 몸통×2
#     ④지금 봉 종가가 봉 범위 위쪽 25% 안(말아올림). 롱만. 손절: 지금 봉 저가까지 거리(1~2.5% 자름).
Q2_WICK_X, Q2_TOP = 2.0, 0.25


def _body(b, k):
    return abs(b["c"][k] - b["o"][k])


@register("Q2 말아올린 아랫꼬리 롱", [
    ("①직전 3봉 연속 음봉", lambda x, c, i: i >= 3 and all(x["b"]["c"][k] < x["b"]["o"][k] for k in (i - 3, i - 2, i - 1))),
    ("②음봉 몸통 줄어듦", lambda x, c, i: i >= 3 and _body(x["b"], i - 3) > _body(x["b"], i - 2) > _body(x["b"], i - 1)),
    ("③아랫꼬리≥몸통×2", lambda x, c, i: (min(x["b"]["o"][i], x["b"]["c"][i]) - x["b"]["l"][i]) >= Q2_WICK_X * max(_body(x["b"], i), 1e-9)),
    ("④종가 위25%", lambda x, c, i: x["b"]["h"][i] > x["b"]["l"][i] and (x["b"]["h"][i] - x["b"]["c"][i]) <= Q2_TOP * (x["b"]["h"][i] - x["b"]["l"][i])),
])
def q2_side(x, ctx, i):
    b = x["b"]
    return 1, (b["c"][i] - b["l"][i]) / b["c"][i]


# Q2b 말아올린 아랫꼬리 롱 (몸통 줄어듦 뺌) — 2026-10-11 사용자 결정: "몸통줄어듦은 빼도 돼"
#     Q2 계열 2번째. 조건 ①③④ · 숫자는 Q2 와 같음(바꾸지 않음). ⚠ Q2 빼 보기 표에서 이 결과를 이미 본 뒤에 고른 변형
#     (사후 선택) → 통과가 나와도 앞으로 쌓이는 새 거래일로 다시 확인해야 함.
@register("Q2b 말아올린 아랫꼬리 롱(몸통줄어듦 뺌)", [
    ("①직전 3봉 연속 음봉", lambda x, c, i: i >= 3 and all(x["b"]["c"][k] < x["b"]["o"][k] for k in (i - 3, i - 2, i - 1))),
    ("③아랫꼬리≥몸통×2", lambda x, c, i: (min(x["b"]["o"][i], x["b"]["c"][i]) - x["b"]["l"][i]) >= Q2_WICK_X * max(_body(x["b"], i), 1e-9)),
    ("④종가 위25%", lambda x, c, i: x["b"]["h"][i] > x["b"]["l"][i] and (x["b"]["h"][i] - x["b"]["c"][i]) <= Q2_TOP * (x["b"]["h"][i] - x["b"]["l"][i])),
])
def q2b_side(x, ctx, i):
    b = x["b"]
    return 1, (b["c"][i] - b["l"][i]) / b["c"][i]


# 예시 틀(지우고 실제 Q1 을 적을 것):
# @register("Q1 급락 뒤 쌍바닥", [
#     ("①10:45까지 시가대비 -2.5%", lambda x, c, i: ...),
#     ("②두번째 저점이 첫 저점 안 깸", lambda x, c, i: ...),
#     ("③반등봉 VWAP 위 마감", lambda x, c, i: ...),
# ])
# def q1_side(x, ctx, i):
#     return 1, (x["b"]["c"][i] - 저점) / x["b"]["c"][i]


def run():
    days = OL.load()
    pfs = OL.profiles(days)
    rows = []
    for idx, x in enumerate(days):
        if pfs[idx] is None:
            continue
        ctx = dict(pf=pfs[idx], prev=days[idx - 1] if idx > 0 else None)
        for nm, (fn, abl) in SIGS.items():
            for tag, f in [("전체", fn)] + [(f"빼기 {a}", g) for a, g in abl]:
                sg = f(x, ctx)
                if not sg:
                    continue
                i, s, sd = sg
                for ex, (tp, hold) in OL.EXITS.items():
                    t = OL.trade(x, i, s, sd, tp, hold)
                    if t:
                        t.update(sig=nm, var=tag, ex=ex)
                        rows.append(t)
    T = pd.DataFrame(rows)
    if T.empty:
        print("수식 없음 (SIGS 비어 있음)")
        return
    T.to_csv(OL.ROOT / "research/dd/own_lab_qa_trades.csv", index=False, encoding="utf-8-sig")

    def cell(g):
        return "0" if len(g) == 0 else f"{len(g)}회 {(g.R > 0).mean():.0%} 평균 {g.R.mean():+.2f} 합 {g.R.sum():+.1f}R"
    L = ["# own_lab_qa — 트랙 Q 사용자 관점 수식", "", "| 수식 | 변형 | 청산 | 앞 (~2025-09) | 뒤 (2025-10~2026-09-22) | 최근 9/1~ | 통과 |", "|---|---|---|---|---|---|---|"]
    for (nm, var, ex), g in T.groupby(["sig", "var", "ex"], sort=False):
        a, b, c = g[g.d <= OL.A_END], g[(g.d > OL.A_END) & (g.d <= OL.B_END)], g[g.d > date(2026, 8, 31)]
        ok = var == "전체" and len(a) >= 20 and len(b) >= 20 and a.R.mean() > 0 and b.R.mean() > 0
        L.append(f"| {nm} | {var} | {ex} | {cell(a)} | {cell(b)} | {cell(c)} | {'**예**' if ok else ''} |")
    (OL.ROOT / "research/reports/own_lab_qa.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    run()
