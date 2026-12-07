# -*- coding: utf-8 -*-
"""
h003_g1_er_ema9 — G1 효율비(Kaufman ER, 10봉) 높은 구간에서 EMA9 방향 눌림 (일반 탐색)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다. 바꾸고 싶으면 새 hNNN 으로.
  s_er10 = 진입 방향 부호 × (종가 − 10봉 전 종가) / 10봉 동안 |봉간 종가 변화| 합  (5분봉, 전일 봉 포함)
  롱 기준(숏은 거울): s_er10 ≥ 0.4 · EMA9 > EMA21 · 이 봉 저가가 EMA9 에 닿음(저가 ≤ EMA9)
  · 종가는 EMA9 위 · 양봉 → 다음 봉 시가 진입.
  손절 = 신호 봉 저/고 (폭 1.0%~2.5%, ② 와 같은 방식). 익절 +3% · 보유 120분.

실행
  python research/tests/h003_g1_er_ema9.py --period smoke
  python research/harness.py lock research/tests/h003_g1_er_ema9.py "설명"
  python research/tests/h003_g1_er_ema9.py
  python research/tests/h003_g1_er_ema9.py --period hold    # 찾기 통과한 경우만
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
ER_N = 10
CONDS = [
    ("효율비(10봉) 진입 방향 0.4+", "s_er10", ">=", 0.40),
    ("EMA9 > EMA21 (진입 방향)", "s_ema_gap", ">", 0.0),
    ("이 봉이 EMA9 에 닿음", "s_ema9_touch", "==", 1),
    ("종가 EMA9 유리한 쪽", "s_close_ema9", ">", 0.0),
    ("진입 방향 색 봉", "s_body", ">", 0.0),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_er10": "카우프만 KAMA 에서 흔히 '추세'로 보는 0.3~0.5 구간의 가운데 0.4 (운영자 타점 값 아님 — 일반 탐색)",
    "s_ema_gap": "EMA9 방향 = 추세 방향 (부호만)",
    "s_ema9_touch": "눌림 정의: 신호 봉 저가(숏은 고가)가 EMA9 에 닿음",
    "s_close_ema9": "닿은 뒤 종가는 EMA9 유리한 쪽에서 마감 (지지 확인)",
    "s_body": "② 처럼 진입 방향 색 봉으로 확인",
}
META = dict(
    family="explore",
    source="G1 효율비(Kaufman ER) — '잡음 대비 진짜 움직임' 수식으로 추세 구간을 고르고 그 안의 EMA9 눌림만",
    parent=None,
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE} buf={STOP_BUF} k={STOP_K}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


def extra_feats(ctx, i, side, f):
    """i 번째 5분봉 완성 시점까지의 값만 쓴다 (전일 봉 + 오늘 b5[:i+1])"""
    b = ctx.b5[i]
    closes = [x["c"] for x in ctx.hist5 + ctx.b5[:i + 1]]
    if len(closes) > ER_N:
        path = sum(abs(closes[k] - closes[k - 1]) for k in range(len(closes) - ER_N, len(closes)))
        f["s_er10"] = side * (closes[-1] - closes[-1 - ER_N]) / path if path > 0 else 0.0
    e9 = E.ema(closes, 9)[-1]
    f["s_ema9_touch"] = int(b["l"] <= e9) if side > 0 else int(b["h"] >= e9)
    f["s_close_ema9"] = side * (b["c"] / e9 - 1)
    return f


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
                f = extra_feats(ctx, i, side, E.feats(ctx, i, side))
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
