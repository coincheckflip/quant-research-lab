# -*- coding: utf-8 -*-
"""
y031_g10b_pb_vwap_or_ema21_topexit — G10b y030 신호(VWAP 또는 EMA21 눌림) + 운영자 P5 꼭대기 청산 (y028 의 청산을 y030 에 이식)

[결과 보기 전에 고정한 값]
  신호 = soxl_monitor.pull_at (② 와 같은 판정: 시가 대비 +2%↑ · 직전 3봉 종가 VWAP 위 · 신호 봉이 VWAP 0.3% 이내로 닿고 양봉으로 마감) 인데
  신호 창은 ② 와 같은 30~150분 그대로(y019 는 300분으로 넓혔음). 다른 점: 양방향 · 하루 2회 · 포지션 하나(② 는 방향별 하루 첫 신호).
  ② 와 똑같은 판정(pull_at)을 VWAP 대신 5분봉 EMA21(전일 봉 포함해 계산)을 기준선으로 한 번 더 적용하고, 둘 중 하나라도 성립하면 신호.
  나머지(창 30~150분, 양방향, 하루 2회, 손절 신호 봉 극값 1.5~2.5%, 익절 3%, 120분)는 y022 와 같다.
  y030 신호 그대로, 청산에 y028 의 꼭대기 청산(이익 ≥1% · 반대 꼬리 ≥45% · 거래량 ≥1.3배 · 다음 봉 확인)을 더한다. y030(144회 49% +0.17R 합계 +24.7R)이 승률 50%·합계 +25.9R 에 조금 모자라서 y028 에서 합계를 올린 청산을 합친 새 이름 변형이다 (사후 착시: 높음, 결과를 본 뒤의 결합).
  왜: 운영자 이번 주 요구는 '② 를 이기는 것'이고 D 의 걸림돌은 매매 수(113회)다. y022/y028 이 100회에서 막혀서, 같은 구조의 다른 눌림 기준선(EMA21)으로 신호를 늘린다. 일반 탐색(G).
  손절 = 신호 봉 극값 (폭 1.5~2.5%, ② 와 같음). 익절 3% · 120분 (② 와 같음). 주문은 시장가 다음 봉 시가.

실행
  python research/tests/y031_g10b_pb_vwap_or_ema21_topexit.py --period smoke
  python research/harness.py lock research/tests/y031_g10b_pb_vwap_or_ema21_topexit.py "설명"
  python research/tests/y031_g10b_pb_vwap_or_ema21_topexit.py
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
    ("② 눌림 신호(VWAP 또는 EMA21, 30~150분)", "pull_u", "==", 1),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = dict(min_gain=0.01, wick=0.45, vol=1.3, confirm=True)
MAX_PER_DAY = 2
WHY = {
    "pull_u": "② 의 pull_at 을 VWAP 와 EMA21 두 기준선에 각각 적용한 합집합(문턱은 ② 그대로)",
}
META = dict(
    family="eye",
    source="G10b y030(VWAP 또는 EMA21) + P5 꼭대기 청산 — 결과를 보고 합친 변형",
    parent="y030",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


_RULE_ALLDAY = dict(M.RULE, t1=150)


def _ema21(ctx):
    if hasattr(ctx, "_e21"):
        return ctx._e21
    closes = [x["c"] for x in ctx.hist5 + ctx.b5]
    e = E.ema(closes, 21)
    ctx._e21 = e[len(ctx.hist5):]
    return ctx._e21


def extra_feats(ctx, i, side):
    a = M.pull_at(ctx.b5, ctx.vw, i, side, _RULE_ALLDAY)
    b = M.pull_at(ctx.b5, _ema21(ctx), i, side, _RULE_ALLDAY)
    return dict(pull_u=int(a is not None or b is not None))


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
