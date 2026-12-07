# -*- coding: utf-8 -*-
"""
y023_f7_pb_confirm_bar — F7 y021 신호 뒤 '한 봉 더 확인' 후 진입 (P4: 다음 캔들 종가를 기다렸다면 평단이 좋았다)

[결과 보기 전에 고정한 값]
  y021 신호가 봉 j−1 에서 성립한 뒤, 봉 j 가 진입 방향 양(음)봉이면서 종가가 j−1 종가를 넘어(내려) 마감하면 다음 봉 시가에 진입(확인 한 봉). 손절은 신호 봉 j−1 의 극값.
  (y021 설명) 신호 = soxl_monitor.pull_at (② 와 같은 판정: 시가 대비 +2%↑ · 직전 3봉 종가 VWAP 위 · 신호 봉이 VWAP 0.3% 이내로 닿고 양봉으로 마감) 인데
  신호 창은 ② 와 같은 30~150분 그대로(y019 는 300분으로 넓혔음). 다른 점: 양방향 · 하루 2회 · 포지션 하나(② 는 방향별 하루 첫 신호).
  거기에 운영자 눈: 진행 방향 반대 꼬리가 작아야 한다 — s_bad_wick ≤ 0.10 (고저폭 대비). 운영자 타점 4건의 값이 0.006 · 0.017 · 0.098 · 0.25 (3건이 0.10 이하).
  손절 = 신호 봉 극값 (폭 1.5~2.5%, ② 와 같음). 익절 3% · 120분 (② 와 같음). 주문은 시장가 다음 봉 시가.
  y019 결과(30~90분 75% +0.71R, 90분 이후 −0.1R)를 보고 창을 ② 원래 창으로 되돌린 새 이름 변형(사후 착시: 중~높음 — 꼬리 문턱도 ② 승패 비교에서 가져옴).

실행
  python research/tests/y023_f7_pb_confirm_bar.py --period smoke
  python research/harness.py lock research/tests/y023_f7_pb_confirm_bar.py "설명"
  python research/tests/y023_f7_pb_confirm_bar.py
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
T0, T1 = 35, 155
CONDS = [
    ("직전 봉에서 ② 눌림 신호(30~150분)", "pull_prev", "==", 1),
    ("직전 봉 반대 꼬리 10% 이하", "wick_prev", "<=", 0.10),
    ("이번 봉이 진입 방향 마감 + 종가 갱신", "confirm", "==", 1),
]
STOP_MODE, STOP_BUF, STOP_K = "custom", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "pull_prev": "y021 과 같은 ② 신호(창 30~150분), 한 봉 앞 시점",
    "wick_prev": "y021 과 같은 0.10",
    "confirm": "운영자 10/15 00:09 숏 반성: 다음 캔들 종가에 들어갔다면 평단 +0.21% 유리(5분봉 종가 116.47 vs 실제 116.22)",
}
META = dict(
    family="eye",
    source="P4 진입 타이밍: 10/15 00:09 숏 반성 '다음 캔들 종가에 들어가지 못하고 못 참고 빨리 눌러서 평단이 좋지 않다' — y021 에 확인 봉을 더함",
    parent="y021",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


_RULE_ALLDAY = dict(M.RULE, t1=150)


def extra_feats(ctx, i, side):
    b5 = ctx.b5
    if i < 1:
        return {}
    ref = M.pull_at(b5, ctx.vw, i - 1, side, _RULE_ALLDAY)
    cd = E.candle(b5[i - 1])
    wick_prev = cd["upw"] if side > 0 else cd["low"]          # 진행 방향 반대 꼬리(롱=윗꼬리) / 고저폭
    b, p = b5[i], b5[i - 1]
    conf = int((b["c"] - b["o"]) * side > 0 and (b["c"] - p["c"]) * side > 0)
    return dict(pull_prev=int(ref is not None), wick_prev=wick_prev, confirm=conf)


def custom_stop(ctx, i, side):
    p = ctx.b5[i - 1]
    return p["l"] if side > 0 else p["h"]


def make_trade(ctx, i, side):
    sp = custom_stop(ctx, i, side) if STOP_MODE == "custom" else E.stop_price(ctx, i, side, STOP_MODE, STOP_BUF, STOP_K)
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
