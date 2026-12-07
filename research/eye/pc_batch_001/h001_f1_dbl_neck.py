# -*- coding: utf-8 -*-
"""
h001_f1_dbl_neck — F1 급락 뒤 쌍바닥 롱 (P1), 넥라인 돌파 요구 O

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다. 바꾸고 싶으면 새 hNNN 으로.
  시가 대비 −3% 이하 급락한 날, 쌍바닥(차 ≤0.6%, 간격 ≥3봉, 최근 24봉)이 생기고
  신호 봉 종가가 넥라인(두 바닥 사이 고점)을 넘었으며 받침 꼬리 ≥30% → 다음 봉 시가 롱.
  손절 = 쌍바닥 극값 −0.2%. 익절 +3% · 보유 120분.
  짝 가설 h002 = 넥라인 돌파 조건만 뺀 것 (10/10 실패는 돌파 전 진입).

실행
  python research/tests/h001_f1_dbl_neck.py --period smoke
  python research/harness.py lock research/tests/h001_f1_dbl_neck.py "설명"
  python research/tests/h001_f1_dbl_neck.py
  python research/tests/h001_f1_dbl_neck.py --period hold    # 찾기 통과한 경우만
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
SIDES = (1,)                    # 롱만 (P1 은 급락 뒤 롱)
T0, T1 = 30, 300                # 신호 봉 시작 시각 범위(개장 후 분)
CONDS = [
    ("시가 대비 −3% 이하 급락", "s_open_move", "<=", -0.03),
    ("쌍바닥 있음", "dbl", "==", 1),
    ("넥라인 종가 돌파", "dbl_neck_break", "==", 1),
    ("받침 꼬리 30%+", "s_rej_wick", ">=", 0.30),
]
STOP_MODE, STOP_BUF, STOP_K = "dbl", 0.002, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_open_move": "10/9 −5.7%, 10/10 −6.0% 둘 다 −3%보다 훨씬 큼 → 넓게 −3%",
    "dbl": "10/10 쌍바닥 차 0.06%·간격 16봉 → 기본값(차 0.6%·간격 3봉 이상)으로 넓게",
    "dbl_neck_break": "10/10 실패는 넥라인 돌파 전(0) 진입 → 돌파(1) 요구",
    "s_rej_wick": "10/9 성공 64%, 10/10 실패 2% → 그 사이 30%",
}
META = dict(
    family="eye",
    source="P1 '개장 후 급락 뒤 쌍바닥 → 상승 (9/29 와 같은 맥락)' (10/9 23:19, 10/10 01:13 롱)",
    parent=None,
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

    def shadow(s):
        ctx = cand_ctx.get(s["date"])
        if ctx is None:
            return None
        i = s["m"] // 5
        r, _ = make_trade(ctx, i, s["side"])
        return r["R"] if r else None

    return trades, fn, skip, shadow


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="disc", choices=["smoke", "disc", "hold"])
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
        verdict, m, mb = H.judge(__file__, a.period, tr)
        print(f"  건너뜀: {skip}")
        card.write(__file__, a.period, verdict, m, mb, tr, funnel=fn.summary(), meta=META, shadow=shadow)
