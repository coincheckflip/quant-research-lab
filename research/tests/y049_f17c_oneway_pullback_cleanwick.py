# -*- coding: utf-8 -*-
"""
y049_f17c_oneway_pullback_cleanwick — F17c y008(원웨이 첫 눌림 + 꼭대기 청산) + 반대 꼬리 ≤10%

[결과 보기 전에 고정한 값]
  y008 그대로에 s_bad_wick ≤ 0.10 한 조건만 더한다. F17 계열 3번째.
  운영자 눈 '오늘 같은 날이 원웨이'를 반대로 활용: 같은 색 3봉+ 강한 진행(평균 몸통 0.8~3%) 뒤 단 한 봉 눌림, 다시 같은 색 봉이면 진입.
  · 신호 봉 i 는 유리한 색, i−1 은 반대색(눌림 1봉), i−2 부터 거슬러 같은 색 연속 3봉 이상 (fw_prior_run ≥ 3)
  · 그 연속 구간 평균 몸통 0.8%~3% (fw_prior_body)
  · VWAP 유리한 쪽 연속 6봉+ (s_vwap_run ≥ 6)
  손절: 눌림 봉·신호 봉 두 봉의 극값 ∓0.1% (폭 1.0~2.5%). 익절 없음, 청산 = 꼭대기 신호(min_gain 1%, wick 45%, vol 1.3배, 다음 봉 확인) 또는 보유 240분 또는 손절.
  하루 2회 · 양방향 · 30~300분.

실행
  python research/tests/y049_f17c_oneway_pullback_cleanwick.py --period smoke
  python research/harness.py lock research/tests/y049_f17c_oneway_pullback_cleanwick.py "설명"
  python research/tests/y049_f17c_oneway_pullback_cleanwick.py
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
    ("신호 봉 유리한 색 + 바로 앞 1봉 눌림", "fw_pull1", "==", 1),
    ("눌림 앞 같은 색 3봉+", "fw_prior_run", ">=", 3),
    ("그 구간 평균 몸통 0.8%+", "fw_prior_body", ">=", 0.008),
    ("그 구간 평균 몸통 3% 이하", "fw_prior_body", "<=", 0.03),
    ("VWAP 유리한 쪽 6봉+", "s_vwap_run", ">=", 6),
    ("반대 꼬리 고저폭의 10% 이하", "s_bad_wick", "<=", 0.10),
]
STOP_MODE, STOP_BUF, STOP_K = "custom", 0.001, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = None, 240
TOP_EXIT = dict(min_gain=0.01, wick=0.45, vol=1.3, confirm=True)
MAX_PER_DAY = 2
WHY = {
    "s_bad_wick": "운영자 타점 4건 0.006·0.017·0.098·0.25 → 0.10 (y021 과 같음, 이전 해 표본 밖 확인에서 ② 계열에 유효)",
    "fw_pull1": "원웨이 첫 눌림 = 반대색 1봉 뒤 같은 색 (큐 F6)",
    "fw_prior_run": "큐 F6 s_color_run ≥ 3 을 눌림 앞 구간에 적용",
    "fw_prior_body": "큐 F6 0.8~3%",
    "s_vwap_run": "큐 F6 ≥ 6봉",
}
META = dict(
    family="eye",
    source="P7 '오늘 같은 날이 원웨이' 를 반대로 — 진행이 강한 날의 첫 눌림 재진입 + P5 꼭대기 청산(10/14 03:35, 10/15 00:40·01:33)",
    parent="y008",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop="눌림 봉·신호 봉 극값 ∓0.1%, 폭 1.0%~2.5%",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


def extra_feats(ctx, i, side):
    b5 = ctx.b5
    if i < 5:
        return {}
    col = lambda x: (x["c"] - x["o"]) * side
    pull1 = int(col(b5[i]) > 0 and col(b5[i - 1]) < 0)
    run, bodies = 0, []
    for k in range(i - 2, -1, -1):
        if col(b5[k]) > 0:
            run += 1
            bodies.append(abs(b5[k]["c"] / b5[k]["o"] - 1))
        else:
            break
    return dict(fw_pull1=pull1, fw_prior_run=run, fw_prior_body=(sum(bodies) / len(bodies)) if bodies else 0.0)


def custom_stop(ctx, i, side):
    seg = ctx.b5[i - 1:i + 1]
    p = min(x["l"] for x in seg) if side > 0 else max(x["h"] for x in seg)
    return p * (1 - side * STOP_BUF)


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
