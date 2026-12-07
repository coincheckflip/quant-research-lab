# -*- coding: utf-8 -*-
"""
y035_g14_pb_move15 — G14 ② 의 '시가 대비 +2%' 를 +1.5% 로 완화 (나머지 ② 그대로, 창 30~150분, 하루 2회 양방향)

[결과 보기 전에 고정한 값]
  신호 = soxl_monitor.pull_at (② 와 같은 판정: 시가 대비 +2%↑ · 직전 3봉 종가 VWAP 위 · 신호 봉이 VWAP 0.3% 이내로 닿고 양봉으로 마감) 인데
  신호 창은 ② 와 같은 30~150분 그대로(y019 는 300분으로 넓혔음). 다른 점: 양방향 · 하루 2회 · 포지션 하나(② 는 방향별 하루 첫 신호).
  y022 와 같고 pull_at 의 move 만 0.02 → 0.015. 일반 탐색 G14 계열 1번째(완화 3종: move / touch / n_above 를 각각 하나씩 사전 고정).
  목적: 신호를 늘렸을 때 추가 매매에 스스로 엣지(평균 R ≥ +0.1R)가 있는지(eye/added_edge.py) — D 의 채우기 통과 허점을 피한 확장이 되는지.
  손절 = 신호 봉 극값 (폭 1.5~2.5%, ② 와 같음). 익절 3% · 120분 (② 와 같음). 주문은 시장가 다음 봉 시가.

실행
  python research/tests/y035_g14_pb_move15.py --period smoke
  python research/harness.py lock research/tests/y035_g14_pb_move15.py "설명"
  python research/tests/y035_g14_pb_move15.py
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
    ("② 눌림 신호(30~150분)", "pull2", "==", 1),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "pull2": "② 의 pull_at 에서 move 2%→1.5% 만 바꿈",
}
META = dict(
    family="eye",
    source="G14 ② 판정 한 가지만 완화(move 2%→1.5%) — 추가 매매의 자체 엣지 확인",
    parent="y022",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


_RULE_ALLDAY = dict(M.RULE, t1=150, move=0.015)


def extra_feats(ctx, i, side):
    return dict(pull2=int(M.pull_at(ctx.b5, ctx.vw, i, side, _RULE_ALLDAY) is not None))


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
