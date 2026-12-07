# -*- coding: utf-8 -*-
"""
y016_f11a_dblfail_short_pm1 — F11a y015 진입 + 운영자 채점식 청산(익절 1% · 손절 1% · 120분) ※ 사후 착시 위험: 높음

[결과 보기 전에 고정한 값]
  y015 와 진입 조건은 완전히 같고 청산만 운영자의 채점 방식(±1% 먼저 닿는 쪽)으로 바꾼다.
  y015 신호 진단(5b)에서 운영자 채점식 적중 59% / 실패 39% 였기 때문(결과를 본 뒤 고른 청산이라 사후 착시 높음). 아래는 y015 의 원래 설명:
  y013 신호 진단(5b)에서 급락일 2차 터치 롱 신호가 세 구간(2025-10~03, 04~06, 07~09) 모두 30·120분 평균이 음수(120분 −0.46/−0.74/−0.15%),
  운영자 채점식 적중 34/44/42% < 실패 62/56/58% 였다. 그 방향을 뒤집어 같은 자리에서 숏(저점 재이탈 추종).
  이는 결과를 본 뒤 방향을 바꾼 새 이름 변형이므로 같은 데이터에서의 판정(full)은 믿지 않고, **새 날짜(2026-09-23~) 전진 시험**만 증거로 본다.
  · 급락일(숏 기준 s_open_move ≥ +3%) · 2차 터치 dbl2 · 사이 반등 ≥ 1.0% · 현재 봉 아랫꼬리(받침 꼬리) ≥ 30% (숏에겐 s_bad_wick)
  · 진입 숏, 손절 = 신호 봉 고가 +0.1% (폭 1.0~2.5%), 익절 3% · 120분 · 하루 2회 · 30~300분.

실행
  python research/tests/y016_f11a_dblfail_short_pm1.py --period smoke
  python research/harness.py lock research/tests/y016_f11a_dblfail_short_pm1.py "설명"
  python research/tests/y016_f11a_dblfail_short_pm1.py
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
    ("시가 대비 −3% 이하 급락(숏 기준 +3%)", "s_open_move", ">=", 0.03),
    ("2차 터치(첫 저점과 0.6% 이내)", "dbl2", "==", 1),
    ("두 저점 사이 반등 1.0%+", "dbl2_bounce", ">=", 0.010),
    ("아랫꼬리 30%+ (매수 받침)", "s_bad_wick", ">=", 0.30),
]
STOP_MODE, STOP_BUF, STOP_K = "pct", 0.0, 0.01
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.01, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_open_move": "y013 과 같은 급락일 정의의 반대 방향",
    "dbl2": "y013 과 같음",
    "dbl2_bounce": "y013 과 같음",
    "s_bad_wick": "y013 의 받침 꼬리 30% 와 같은 봉 조건(숏에겐 반대 꼬리)",
}
META = dict(
    family="eye",
    source="y013 의 반대 — 쌍바닥처럼 보여도 급락일에는 재이탈 (결과를 본 뒤 방향 반전, 사후 착시 높음)",
    parent="y015",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop="신호 봉 종가 기준 고정 1.0% (운영자 채점식)",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


def extra_feats(ctx, i, side):
    b5 = ctx.b5
    lows, _ = E.swing_points(b5, i)
    cur = b5[i]["l"]
    best = None
    for j in lows:
        if j > i - 3 or j < i - 36:
            continue
        diff = abs(cur / b5[j]["l"] - 1)
        if diff > 0.006:
            continue
        lvl = min(cur, b5[j]["l"])
        bounce = max(x["h"] for x in b5[j:i + 1]) / lvl - 1
        cand = (i - j, diff, bounce, lvl)
        if best is None or cand[0] < best[0]:
            best = cand
    if best is None:
        return dict(dbl2=0)
    return dict(dbl2=1, dbl2_diff=best[1], dbl2_bounce=best[2], dbl2_lvl=best[3])


def custom_stop(ctx, i, side):
    return ctx.b5[i]["h"] * (1 + STOP_BUF)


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
