# -*- coding: utf-8 -*-
"""
y051_f18_continuation_flag — F18 P3 10/15 00:09 숏 값에서: 약한 추세일(1%+)의 얕은 되돌림(≤25%) 뒤 진행 방향 큰 몸통 봉

[결과 보기 전에 고정한 값]
  운영자 10/15 00:09 숏의 부품 값(1분봉 수집 뒤 처음 계산)에서 규칙을 만든다: 시가 대비 1%+ 진행, VWAP 유리한 쪽 4봉+, 마지막 다리가 진행 방향, 되돌림 25% 이하, 몸통 0.6%+, 반대 꼬리 15% 이하. 손절 신호 봉 극값 1.5~2.5%, 익절 3% · 120분(② 와 같은 청산), 창 30~150분, 양방향 하루 2회. y005(횡보 돌파)는 이 타점을 전혀 못 잡았다(박스 2.2%, 돌파 아님) → 정의를 바꿔 다시.

실행
  python research/tests/y051_f18_continuation_flag.py --period smoke
  python research/harness.py lock research/tests/y051_f18_continuation_flag.py "설명"
  python research/tests/y051_f18_continuation_flag.py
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
T0, T1 = 30, 150
CONDS = [
    ("추세 방향 1%+", "s_open_move", ">=", 0.01),
    ("VWAP 유리한 쪽 4봉+", "s_vwap_run", ">=", 4),
    ("마지막 다리가 진행 방향", "s_leg_with", "==", 1),
    ("되돌림 25% 이하", "retrace", "<=", 0.25),
    ("신호 봉 몸통 진행 방향 0.6%+", "s_body", ">=", 0.006),
    ("반대 꼬리 15% 이하", "s_bad_wick", "<=", 0.15),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_open_move": "운영자 10/15 00:09 숏 값 +1.05% → 1% (② 의 2%보다 낮은 '약한 추세일')",
    "s_vwap_run": "타점 4봉 → 4봉+",
    "s_leg_with": "타점 leg_up=0 (하락 다리 진행 중)",
    "retrace": "타점 0.099 → 25% 이하 (되돌림이 작은 '깃발' 모양)",
    "s_body": "타점 +0.84% → 0.6% 이상",
    "s_bad_wick": "타점 0.131 → 0.15 이하 (y021 의 0.10 보다 살짝 넓게, 타점 값 포함)",
}
META = dict(
    family="eye",
    source="P3 10/15 00:09 숏 — 운영자 말 '횡보 중 잡음 구간에서 손절만 하다가 마지막에 방향성을 보고 잡은 숏', 1분봉 수집 뒤 부품 값을 처음 뽑음(시가 −1.05%, VWAP 아래 4봉, 몸통 +0.84% 큰 음봉, 되돌림 10%)",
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
