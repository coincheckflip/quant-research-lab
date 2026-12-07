# -*- coding: utf-8 -*-
"""
y002_f3_dbl_top_short — F3 급등 뒤 쌍봉 숏 (F1 의 거울, 넥라인 이탈 요구 X)

[결과 보기 전에 고정한 값]
  숏만. 시가 대비 +3% 이상 오른 날(s_open_move ≤ −0.03, 숏 기준), 쌍봉(차 ≤0.6%, 간격 ≥3봉, 최근 24봉),
  윗꼬리 30%+ → 다음 봉 시가 숏. 손절 쌍봉 극값 +0.2%(폭 1.0~2.5%). 익절 3% · 120분.
  운영자 타점 중 거울 사례는 10/9 23:40 숏(고점 뒤 되밀림)뿐이라 값은 F1 에서 그대로 가져옴.

실행
  python research/tests/y002_f3_dbl_top_short.py --period smoke
  python research/harness.py lock research/tests/y002_f3_dbl_top_short.py "설명"
  python research/tests/y002_f3_dbl_top_short.py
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
SIDES = (-1,)
T0, T1 = 30, 300
CONDS = [
    ("시가 대비 +3% 이상 급등(숏 기준 −3%)", "s_open_move", "<=", -0.03),
    ("쌍봉 있음", "dbl", "==", 1),
    ("윗꼬리 30%+", "s_rej_wick", ">=", 0.30),
]
STOP_MODE, STOP_BUF, STOP_K = "dbl", 0.002, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_open_move": "F1(롱 −3%) 의 거울. 10/9 23:40 숏은 시가 대비 +5.6% 자리였음",
    "dbl": "F1 과 같은 기본값 (차 0.6%·간격 3봉+·최근 24봉)",
    "s_rej_wick": "F1 과 같은 30% (숏은 윗꼬리가 받침)",
}
META = dict(
    family="eye",
    source="P1 거울 — 급등일 쌍봉 숏 (운영자 10/9 23:40 숏: 고점 뒤 되밀림) · 쌍바닥 롱 h002 의 짝",
    parent="h002",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE} buf={STOP_BUF} k={STOP_K}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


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
