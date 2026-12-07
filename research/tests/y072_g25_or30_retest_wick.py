# -*- coding: utf-8 -*-
"""
y072_g25_or30_retest_wick — G25 개장 30분 박스(OR30) 가장자리 재시험 + 반대 꼬리 반전 (돌파 단독 아님)

[결과 보기 전에 고정한 값]
  OR30 = 그날 정규장 첫 6개 5분봉(09:30~10:00 ET)의 최고가 ORH·최저가 ORL. 신호 봉은 10:00 이후(T0=30분). 롱: 봉 저가 ≤ ORL×1.003 (박스 아래 가장자리에 닿음), 종가 ≥ ORL (이탈 안 함), 양봉, 아래꼬리 ≥ 봉 범위의 35%. 숏: 거울(봉 고가 ≥ ORH×0.997, 종가 ≤ ORH, 음봉, 윗꼬리 ≥ 35%). 박스 폭이 (ORH−ORL)/ORL ≥ 1.0% 인 날만(너무 좁은 박스 제외). 손절 신호 봉 극값 1.5~2.5%, 익절 3% · 120분, 하루 2회. 모든 숫자 결과 보기 전 고정, 계열 첫 이름.

실행
  python research/tests/y072_g25_or30_retest_wick.py --period smoke
  python research/harness.py lock research/tests/y072_g25_or30_retest_wick.py "설명"
  python research/tests/y072_g25_or30_retest_wick.py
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
    ("OR30 가장자리 닿음+이탈 안 함", "or_touch", "==", 1),
    ("반대 꼬리 35%+ & 방향 봉", "or_wick", "==", 1),
    ("박스 폭 ≥ 1.0%", "or_w", ">=", 0.010),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "or_touch": "G6: 개장 30분 박스 가장자리 재시험 (0.3% 안)",
    "or_wick": "반대 꼬리 35% + 방향 봉 — 받침/저항 확인",
    "or_w": "좁은 박스는 잡음 — 1.0% 이상",
}
META = dict(
    family="eye",
    source="G6 OR30 재시험 후 반대 꼬리 (돌파 단독 아님)",
    parent=None,
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE} buf={STOP_BUF}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────



def extra_feats(ctx, i, side):
    b5 = ctx.b5
    if i < 6 or len(b5) < 7:
        return dict(or_touch=0, or_wick=0, or_w=0.0)
    orh = max(x["h"] for x in b5[:6]); orl = min(x["l"] for x in b5[:6])
    w = (orh - orl) / orl
    b = b5[i]; rg = b["h"] - b["l"]
    if rg <= 0:
        return dict(or_touch=0, or_wick=0, or_w=w)
    if side > 0:
        touch = int(b["l"] <= orl * 1.003 and b["c"] >= orl)
        wick = int(b["c"] > b["o"] and (min(b["o"], b["c"]) - b["l"]) / rg >= 0.35)
    else:
        touch = int(b["h"] >= orh * 0.997 and b["c"] <= orh)
        wick = int(b["c"] < b["o"] and (b["h"] - max(b["o"], b["c"])) / rg >= 0.35)
    return dict(or_touch=touch, or_wick=wick, or_w=w)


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
    return r, (None if r else "진입불가")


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
