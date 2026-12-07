# -*- coding: utf-8 -*-
"""
y047_f17_pullback_early_cleanwick — F17 y007(눌림 중간 선진입) + 반대 꼬리 ≤10% (꼬리 감각을 다른 운영자 계열에 이식)

[결과 보기 전에 고정한 값]
  y007 의 모든 조건·손절·청산 그대로에 s_bad_wick ≤ 0.10 한 조건만 더한다. 문턱 0.10 은 사전 고정(y021 과 같음). 평가는 full(트랙 D) + 이전 해(old) 둘 다 본다. F17 계열 1번째.
  y004 의 '몸통 진행 방향 0.5%+' 를 뺀 짝. 운영자 10/14 02:34 롱(상상매수)은 눌리는 봉(몸통 −0.23%) 종가에서 샀다.
  · 추세일: s_open_move ≥ +2% (타점 +3.6%) · 마지막 다리가 진행 방향 s_leg_with == 1
  · 되돌림 35~50%: retrace ≥ 0.35 그리고 ≤ 0.50 (타점 0.43)
  · VWAP 유리한 쪽 연속 5봉+: s_vwap_run ≥ 5 (타점 19봉 — 넓게 5)
  · 신호 봉이 눌리는 중: −1.0% ≤ s_body ≤ 0 (타점 −0.23%; 폭락 봉은 제외)
  손절: 직전 확정 스윙 +0.1% (폭 1.0~2.5%). 익절 3% · 120분 · 하루 2회 · 양방향 · 30~300분.

실행
  python research/tests/y047_f17_pullback_early_cleanwick.py --period smoke
  python research/harness.py lock research/tests/y047_f17_pullback_early_cleanwick.py "설명"
  python research/tests/y047_f17_pullback_early_cleanwick.py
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
    ("반대 꼬리 고저폭의 10% 이하", "s_bad_wick", "<=", 0.10),
]
STOP_MODE, STOP_BUF, STOP_K = "swing", 0.001, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_bad_wick": "운영자 타점 4건 0.006·0.017·0.098·0.25 → 0.10 (y021 과 같음, 이전 해 표본 밖 확인에서 ② 계열에 유효)",
    "s_open_move": "운영자 10/14 02:34 롱: 시가 대비 +3.6% → 넓게 2%",
    "s_leg_with": "타점 leg_up=1 (상승 다리 뒤 눌림)",
    "retrace": "타점 0.4329 → 0.35~0.50",
    "s_vwap_run": "타점 19봉 → 넓게 5봉",
    "s_body": "타점 몸통 −0.23% (눌리는 봉에서 선진입) → −1%~0",
}
META = dict(
    family="eye",
    source="P2 변형 — 10/14 02:34 롱(상상매수): 추세일 눌림 43% 중간, 아직 눌리는 봉 종가에서 선진입",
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
