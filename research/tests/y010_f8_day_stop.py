# -*- coding: utf-8 -*-
"""
y010_f8_day_stop — F8a y007 진입 그대로, 손절만 '당일 저점(고점)' (운영자 10/10 방식)

[결과 보기 전에 고정한 값]
  진입 조건은 y007 과 완전히 같다. 달라진 것은 손절뿐:
  · 손절 = 오늘 지금까지의 저점(롱)/고점(숏) ∓0.1%  (운영자 10/10 "손절 = 당일 저점 137.71")
  · 손절 폭 상한 2.5% → 4.0% (당일 극값은 멀 수 있어서). 하한 1.0%.
  익절 3% · 120분 · 하루 2회 동일. 5b 진단에서 y007 신호가 120분 +0.25%(중앙 +0.26%)로 가장 일관되어 F8 의 진입으로 골랐다(매매 결과가 아니라 신호만 본 값).

실행
  python research/tests/y010_f8_day_stop.py --period smoke
  python research/harness.py lock research/tests/y010_f8_day_stop.py "설명"
  python research/tests/y010_f8_day_stop.py
"""
import argparse
import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eye"))
import harness as H  # noqa: E402
import eye_lib as E  # noqa: E402
import card  # noqa: E402

M = H.M
OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq}

# ── 고정 값 ────────────────────────────────────────────
SIDES = (1, -1)
T0, T1 = 30, 300
CONDS = [
    ("추세일 방향 2%+", "s_open_move", ">=", 0.02),
    ("마지막 다리가 진행 방향", "s_leg_with", "==", 1),
    ("되돌림 35%+", "retrace", ">=", 0.35),
    ("되돌림 50% 이하", "retrace", "<=", 0.50),
    ("VWAP 유리한 쪽 5봉+", "s_vwap_run", ">=", 5),
    ("신호 봉이 눌리는 중(몸통 ≤ 0)", "s_body", "<=", 0.0),
    ("폭락 봉 아님(몸통 ≥ −1%)", "s_body", ">=", -0.01),
]
STOP_MODE, STOP_BUF, STOP_K = "day", 0.001, 1.0
SMIN, SMAX = 0.010, 0.040
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_open_move": "운영자 10/14 02:34 롱: 시가 대비 +3.6% → 넓게 2%",
    "s_leg_with": "타점 leg_up=1 (상승 다리 뒤 눌림)",
    "retrace": "타점 0.4329 → 0.35~0.50",
    "s_vwap_run": "타점 19봉 → 넓게 5봉",
    "s_body": "타점 몸통 −0.23% (눌리는 봉에서 선진입) → −1%~0",
}
META = dict(
    family="eye",
    source="F8 손절 비교 — y007 진입 + 당일 저점(고점) 손절 (운영자 10/10 '손절 = 당일 저점')",
    parent="y007",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE} buf={STOP_BUF}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


def extra_feats(ctx, i, side):
    lows, highs = E.swing_points(ctx.b5, i)
    if not lows or not highs:
        return {}
    leg_up = highs[-1] > lows[-1]
    return dict(s_leg_with=int(leg_up == (side > 0)))


def make_trade(ctx, i, side):
    sp = E.stop_price(ctx, i, side, STOP_MODE, STOP_BUF, STOP_K)
    if sp is None:
        return None, "손절가 없음"
    e_est = ctx.b5[i]["c"]
    sd = (e_est - sp) / e_est if side > 0 else (sp - e_est) / e_est
    if sd <= 0 or sd > SMAX:
        return None, f"손절폭 {sd:.2%} 범위 밖"
    if sd < SMIN:
        sp = e_est * (1 - side * SMIN)
    r = E.track_eye(ctx, i, side, sp, tp=TP, hold=HOLD, top_exit=TOP_EXIT)
    return r, None


def run(by_day, days, days_all):
    trades, fn, skip = [], E.Funnel(), {}
    cand_ctx = {}
    for d in days:
        ctx = E.DayCtx(by_day, days_all, d)
        cand_ctx[str(d)] = ctx
        busy_until, n_today = None, 0
        for i in range(1, len(ctx.b5) - 1):
            b = ctx.b5[i]
            if not (T0 <= b["m"] <= T1):
                continue
            for side in SIDES:
                f = E.feats(ctx, i, side)
                f.update(extra_feats(ctx, i, side))
                fn.start(d, b["m"], side, b["c"])
                for name, k, op, thr in CONDS:
                    v = f.get(k, float("nan"))
                    fn.check(name, v == v and OPS[op](v, thr), v, f"{op} {thr}")
                if not fn.finish():
                    continue
                if n_today >= MAX_PER_DAY or (busy_until is not None and ctx.t_entry(i) <= busy_until):
                    skip["포지션 겹침/하루 한도"] = skip.get("포지션 겹침/하루 한도", 0) + 1
                    continue
                r, why = make_trade(ctx, i, side)
                if r is None:
                    skip[why.split(" ")[0]] = skip.get(why.split(" ")[0], 0) + 1
                    continue
                trades.append(dict(date=d, R=r["R"], side=side, why=r["why"], m=b["m"], sd=r["sd"], entry=r["e"],
                                   feat={k: f.get(k) for _, k, _, _ in CONDS}))
                busy_until, n_today = r["t_exit"], n_today + 1
                break

    def shadow(s):                     # 단독 탈락 후보를 '그 조건만 풀었다면' (참고용)
        ctx = cand_ctx.get(s["date"])
        if ctx is None:
            return None
        i = s["m"] // 5
        r, _ = make_trade(ctx, i, s["side"])
        return r["R"] if r else None

    return trades, fn, skip, shadow


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="full", choices=["smoke", "full"])
    a = ap.parse_args()
    if a.period != "smoke":
        H.guard(__file__)
    by_day, days = H.data(a.period)
    days_all = H.all_days("SOXL")[1]
    tr, fn, skip, shadow = run(by_day, days, days_all)
    if a.period == "smoke":
        print(f"smoke {len(days)}일 {len(tr)}회 · 후보 {fn.n_cand} 통과 {fn.n_pass} · 건너뜀 {skip}",
              [(str(t['date']), t['why'], round(t['R'], 2)) for t in tr][:10])
    else:
        verdict, m, mb = H.judge(__file__, "full", tr, track="D")
        print(f"  건너뜀: {skip}")
        card.write(__file__, a.period, verdict, m, mb, tr, funnel=fn.summary(), meta=META, shadow=shadow)
