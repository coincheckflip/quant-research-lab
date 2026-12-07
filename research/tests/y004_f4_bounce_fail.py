# -*- coding: utf-8 -*-
"""
y004_f4_bounce_fail — F4 추세일 되돌림 실패 (하락일 반등 실패 숏 / 상승일 눌림 실패 롱) (P2)

[결과 보기 전에 고정한 값]
  운영자 10/9 23:40 숏(시가 −5.6% 하락일, 직전 하락 다리의 43% 반등 뒤 반대 꼬리 없이 큰 음봉)을 수치로 옮긴다.
  · 추세일: s_open_move ≥ +2% (운영자 타점 +5.6%, 넓게 2%)
  · 마지막 다리가 진행 방향(숏=하락 다리, 롱=상승 다리): s_leg_with == 1
  · 되돌림 30~60%: retrace ≥ 0.30 그리고 ≤ 0.60 (운영자 타점 0.43)
  · 반대 꼬리 작음: s_bad_wick_pct ≤ 0.2% (운영자 말 "아랫꼬리 1% 이상 안 달면 숏" → 숏이면 아랫꼬리. 1% 는 5분봉에선
    항상 참이라 큐 문서의 0.2% 로 줄임. 큐 문서는 s_rej_wick_pct 로 적었으나 그 이름은 숏이면 윗꼬리라 뜻이 달라 s_bad_wick_pct 로 바로잡음)
  · 신호 봉 몸통이 진행 방향 0.5%↑: s_body ≥ 0.005 (운영자 타점 1.47%)
  손절: 직전 확정 스윙 고(저) +0.1% (폭 1.0~2.5%). 익절 3% · 120분 · 하루 2회 · 양방향.

실행
  python research/tests/y004_f4_bounce_fail.py --period smoke
  python research/harness.py lock research/tests/y004_f4_bounce_fail.py "설명"
  python research/tests/y004_f4_bounce_fail.py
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
    ("되돌림 30%+", "retrace", ">=", 0.30),
    ("되돌림 60% 이하", "retrace", "<=", 0.60),
    ("반대 꼬리 0.2% 이하", "s_bad_wick_pct", "<=", 0.002),
    ("몸통 진행 방향 0.5%+", "s_body", ">=", 0.005),
]
STOP_MODE, STOP_BUF, STOP_K = "swing", 0.001, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_open_move": "운영자 10/9 23:40 숏 시가 대비 −5.6% → 넓게 2%",
    "s_leg_with": "운영자 타점 leg_up=0(하락 다리) 에서 반등 중인 숏 — 롱 거울은 상승 다리 눌림",
    "retrace": "운영자 타점 0.43 → 0.30~0.60",
    "s_bad_wick_pct": "운영자 '아랫꼬리 1% 이상 안 달면' → 5분봉 크기에 맞춰 0.2% (타점 값 0.026%)",
    "s_body": "운영자 타점 몸통 +1.47% → 반 이하로 넓게 0.5%",
}
META = dict(
    family="eye",
    source="P2 반등 실패 숏 (10/9 23:37 조건부 → 23:40 숏 진입: 하락일 반등 43% 뒤 꼬리 없는 큰 음봉)",
    parent=None,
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
