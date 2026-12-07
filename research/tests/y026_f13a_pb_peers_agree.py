# -*- coding: utf-8 -*-
"""
y026_f13a_pb_peers_agree — F13a ② 신호(창 30~150분) + 반도체 6종 중 5종 이상 동행 (운영자 P6)

[결과 보기 전에 고정한 값]
  신호 = soxl_monitor.pull_at (② 와 같은 판정: 시가 대비 +2%↑ · 직전 3봉 종가 VWAP 위 · 신호 봉이 VWAP 0.3% 이내로 닿고 양봉으로 마감) 인데
  신호 창은 ② 와 같은 30~150분 그대로(y019 는 300분으로 넓혔음). 다른 점: 양방향 · 하루 2회 · 포지션 하나(② 는 방향별 하루 첫 신호).
  y022 와 같은 신호(② 창 30~150분, 하루 2회 양방향)에 반도체 동행 조건을 얹는다.
  peers_agree = {SOXX, NVDA, AMD, AVGO, MU, TSM} 중 오늘 시가 대비 현재 종가가 진입 방향인 종목 수. ≥ 5 일 때만 진입.
  운영자 P6 "마이크론 하락 5% 인데 나머지는 미비" 를 '혼자 움직이는 종목이 있으면 신뢰 낮춤'으로 일반화. 문턱 5 는 6종 중 한 종목의 이탈은 허용한다는 뜻(사전 고정). 여집합(≤4)은 y027 로 따로 본다.
  손절 = 신호 봉 극값 (폭 1.5~2.5%, ② 와 같음). 익절 3% · 120분 (② 와 같음). 주문은 시장가 다음 봉 시가.

실행
  python research/tests/y026_f13a_pb_peers_agree.py --period smoke
  python research/harness.py lock research/tests/y026_f13a_pb_peers_agree.py "설명"
  python research/tests/y026_f13a_pb_peers_agree.py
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
    ("반도체 6종 중 동행 종목 수", "peers_agree", ">=", 5),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "pull2": "② 의 pull_at 그대로(창 30~150분)",
    "peers_agree": "운영자 P6(10/14 03:35): 마이크론 −5% 인데 나머지 +0.4~0.9% → 한 종목 이탈은 허용(6종 중 5종 이상)이 기본 문턱, 여집합은 대조",
}
META = dict(
    family="eye",
    source="P6 다른 반도체 이탈 — 운영자 10/14 03:35 청산 근거(마이크론만 −5.16%, 나머지 5종 +0.4~0.9%)를 ② 진입 필터로",
    parent="y022",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


_RULE_ALLDAY = dict(M.RULE, t1=150)
PEERS = ("SOXX", "NVDA", "AMD", "AVGO", "MU", "TSM")
_PB = {}


def _peer_bars(ctx):
    d = ctx.d
    if d not in _PB:
        out = {}
        for p in PEERS:
            bd = H.all_days(p)[0]
            if d in bd:
                bars = M.rth_5m(bd[d], d)
                if bars:
                    out[p] = ({b["m"]: b for b in bars}, bars[0]["o"])
        _PB[d] = out
    return _PB[d]


def extra_feats(ctx, i, side):
    pb = _peer_bars(ctx)
    m = ctx.b5[i]["m"]
    agree, n = 0, 0
    for p, (bars, o0) in pb.items():
        if m in bars:
            n += 1
            agree += int((bars[m]["c"] / o0 - 1) * side > 0)
    return dict(pull2=int(M.pull_at(ctx.b5, ctx.vw, i, side, _RULE_ALLDAY) is not None), peers_agree=agree if n == len(PEERS) else float("nan"))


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
