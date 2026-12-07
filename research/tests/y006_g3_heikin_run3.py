# -*- coding: utf-8 -*-
"""
y006_g3_heikin_run3 — G3 하이킨아시 같은 색 3봉째 + 반대 꼬리 없는 봉 (일반 탐색)

[결과 보기 전에 고정한 값]
  5분봉(전일 포함)으로 하이킨아시: HA종가=(시+고+저+종)/4, HA시가=(직전 HA시가+HA종가)/2.
  신호: HA 같은 색 연속이 **정확히 3봉째**(처음 3봉이 된 순간) + 그 HA 봉의 반대 꼬리(롱=아랫꼬리) ≤ HA 폭의 5%.
  진입 다음 봉 시가. 양방향. 손절 신호 봉 저(고) (폭 1.0~2.5%). 익절 3% · 120분 · 하루 2회 · 30~300분.

실행
  python research/tests/y006_g3_heikin_run3.py --period smoke
  python research/harness.py lock research/tests/y006_g3_heikin_run3.py "설명"
  python research/tests/y006_g3_heikin_run3.py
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
    ("하이킨아시 같은 색 정확히 3봉째", "ha_run3", "==", 1),
    ("HA 반대 꼬리 폭의 5% 이하", "ha_wick", "<=", 0.05),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
META = dict(
    family="explore",
    source="G3 하이킨아시 3봉 + 꼬리 없는 봉 — 원웨이(P7) 감지용 자체 변형, 교과서 값(3봉, 꼬리 5%)",
    parent=None,
    conds=[("하이킨아시 같은 색 정확히 3봉째", "ha_run3 == 1", "교과서 3봉"),
           ("HA 반대 꼬리 폭의 5% 이하", "ha_wick <= 0.05", "꼬리 없는 강한 봉 = 교과서 정의")],
    stop=f"{STOP_MODE}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


def _ha(ctx):
    if hasattr(ctx, "_ha"):
        return ctx._ha
    seq = ctx.hist5 + ctx.b5
    out, po, pc = [], None, None
    for x in seq:
        c = (x["o"] + x["h"] + x["l"] + x["c"]) / 4
        o = x["o"] if po is None else (po + pc) / 2
        h, l = max(x["h"], o, c), min(x["l"], o, c)
        out.append((o, h, l, c))
        po, pc = o, c
    ctx._ha = out
    return out


def extra_feats(ctx, i, side):
    ha = _ha(ctx)
    k = len(ctx.hist5) + i
    run = 0
    for j in range(k, -1, -1):
        if (ha[j][3] - ha[j][0]) * side > 0:
            run += 1
        else:
            break
    o, h, l, c = ha[k]
    rg = h - l
    wick = ((min(o, c) - l) if side > 0 else (h - max(o, c))) / rg if rg > 0 else 1.0
    return dict(ha_run3=int(run == 3), ha_wick=wick)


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
