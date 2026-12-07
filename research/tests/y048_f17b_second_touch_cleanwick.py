# -*- coding: utf-8 -*-
"""
y048_f17b_second_touch_cleanwick — F17b y013(쌍바닥 2차 터치 롱) + 반대(윗) 꼬리 ≤10%

[결과 보기 전에 고정한 값]
  y013 그대로(받침 아랫꼬리 ≥30%)에 윗꼬리 s_bad_wick ≤ 0.10 한 조건을 더한다. F17 계열 2번째.
  운영자 10/9 23:19 롱("개장 후 급락 뒤 쌍바닥 → 상승")은 eye_lib 의 dbl 이 못 본 자리였다(dbl=0): 두 번째 저점이 바로 그 신호 봉이라
  양옆 2봉 확인 전이기 때문. 운영자 눈은 '저점을 다시 찍고 꼬리로 받친 그 봉'에서 사므로, 두 번째 저점을 현재 봉으로 본다.
  · 급락일: s_open_move ≤ −3%
  · 2차 터치: 직전 확정 스윙 저점 j(3봉 이상 전, 최근 36봉 안) 중 현재 봉 저가와 0.6% 이내인 것이 있음 (dbl2 == 1)
  · 사이 반등 ≥ 1.0% (두 저점 사이 고가 / 낮은 저점 − 1)
  · 받침 꼬리 ≥ 30% (현재 봉 아랫꼬리 / 고저폭)
  손절 = 두 저점 중 낮은 값 −0.2% (폭 1.0~2.5%). 익절 3% · 120분 · 하루 2회 · 롱만 · 30~300분.
  (타점 10/9 23:19 : 시가 −5.7%, 첫 저점 22:50 138.905, 둘째 저점 23:10 138.4(차 0.36%), 사이 반등 +2.4%, 받침꼬리 64%)

실행
  python research/tests/y048_f17b_second_touch_cleanwick.py --period smoke
  python research/harness.py lock research/tests/y048_f17b_second_touch_cleanwick.py "설명"
  python research/tests/y048_f17b_second_touch_cleanwick.py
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
SIDES = (1,)
T0, T1 = 30, 300
CONDS = [
    ("시가 대비 −3% 이하 급락", "s_open_move", "<=", -0.03),
    ("2차 터치(첫 저점과 0.6% 이내)", "dbl2", "==", 1),
    ("두 저점 사이 반등 1.0%+", "dbl2_bounce", ">=", 0.010),
    ("받침 꼬리 30%+", "s_rej_wick", ">=", 0.30),
    ("반대 꼬리 고저폭의 10% 이하", "s_bad_wick", "<=", 0.10),
]
STOP_MODE, STOP_BUF, STOP_K = "custom", 0.002, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_bad_wick": "운영자 타점 4건 0.006·0.017·0.098·0.25 → 0.10 (y021 과 같음, 이전 해 표본 밖 확인에서 ② 계열에 유효)",
    "s_open_move": "운영자 10/9 23:19 시가 −5.7% → 넓게 −3% (h002·y001 과 같음)",
    "dbl2": "운영자 10/9: 두 저점 차 0.36% → eye_lib 기본 허용 0.6%",
    "dbl2_bounce": "운영자 10/9: 사이 반등 +2.4% → 절반 이하로 넓게 1.0%",
    "s_rej_wick": "운영자 10/9 받침꼬리 64%, 10/10 실패 2% 사이 30% (y001 과 같음)",
}
META = dict(
    family="eye",
    source="P1 급락 뒤 쌍바닥 롱 — 10/9 23:19 가 eye_lib 의 확정 스윙 쌍바닥(dbl)에 안 잡힌 이유(2차 저점 = 신호 봉 자체)를 반영한 '2차 터치' 정의",
    parent="y013",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop="두 저점 중 낮은 값 −0.2%, 폭 1.0%~2.5%",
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
    f = extra_feats(ctx, i, side)
    if not f.get("dbl2"):
        return None
    return f["dbl2_lvl"] * (1 - STOP_BUF)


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
