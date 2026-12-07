# -*- coding: utf-8 -*-
"""
y003_g2_supertrend_vwap — G2 슈퍼트렌드(ATR10, ×3) 방향 전환 + VWAP 같은 쪽 (일반 탐색)

[결과 보기 전에 고정한 값]
  5분봉(전일 봉 포함)으로 슈퍼트렌드(Wilder ATR 10, 배수 3). 신호 봉에서 방향이 막 진입 방향으로 전환,
  그 봉 종가가 VWAP 의 진입 쪽 → 다음 봉 시가 진입. 양방향. 손절 = 그 봉 슈퍼트렌드 선(폭 1.0~2.5%).
  익절 3% · 120분 · 하루 2회. 신호 봉 30~300분.

실행
  python research/tests/y003_g2_supertrend_vwap.py --period smoke
  python research/harness.py lock research/tests/y003_g2_supertrend_vwap.py "설명"
  python research/tests/y003_g2_supertrend_vwap.py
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
    ("슈퍼트렌드 진입 방향으로 전환", "st_flip", "==", 1),
    ("VWAP 진입 쪽", "s_vwap_dist", ">", 0),
]
STOP_MODE, STOP_BUF, STOP_K = "custom", 0.0, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
ST_N, ST_MULT = 10, 3.0
META = dict(
    family="explore",
    source="G2 슈퍼트렌드(ATR 10, ×3) 전환 + VWAP — 아룬·칼만처럼 추세 전환을 한 줄 수식으로 잡는 일반 탐색",
    parent=None,
    conds=[("슈퍼트렌드 진입 방향으로 전환", "st_flip == 1", "교과서 값(10, 3)"),
           ("VWAP 진입 쪽", "s_vwap_dist > 0", "②·아룬 모두 VWAP 쪽 필터를 씀 — 역추세 전환 거르기")],
    stop=f"슈퍼트렌드 선, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


def _supertrend(ctx):
    if hasattr(ctx, "_st"):
        return ctx._st
    seq = ctx.hist5 + ctx.b5
    n = len(seq)
    tr = [seq[0]["h"] - seq[0]["l"]] + [max(seq[k]["h"] - seq[k]["l"], abs(seq[k]["h"] - seq[k - 1]["c"]),
                                           abs(seq[k]["l"] - seq[k - 1]["c"])) for k in range(1, n)]
    atr = [None] * n
    if n >= ST_N:
        atr[ST_N - 1] = sum(tr[:ST_N]) / ST_N
        for k in range(ST_N, n):
            atr[k] = (atr[k - 1] * (ST_N - 1) + tr[k]) / ST_N
    fu, fl, dr, line = [None] * n, [None] * n, [0] * n, [None] * n
    for k in range(ST_N - 1, n):
        hl2 = (seq[k]["h"] + seq[k]["l"]) / 2
        bu, bl = hl2 + ST_MULT * atr[k], hl2 - ST_MULT * atr[k]
        if k == ST_N - 1:
            fu[k], fl[k], dr[k] = bu, bl, 1 if seq[k]["c"] >= hl2 else -1
        else:
            pc = seq[k - 1]["c"]
            fu[k] = bu if (bu < fu[k - 1] or pc > fu[k - 1]) else fu[k - 1]
            fl[k] = bl if (bl > fl[k - 1] or pc < fl[k - 1]) else fl[k - 1]
            if dr[k - 1] == 1:
                dr[k] = -1 if seq[k]["c"] < fl[k] else 1
            else:
                dr[k] = 1 if seq[k]["c"] > fu[k] else -1
        line[k] = fl[k] if dr[k] == 1 else fu[k]
    ctx._st = (dr, line)
    return ctx._st


def extra_feats(ctx, i, side):
    dr, line = _supertrend(ctx)
    k = len(ctx.hist5) + i
    ok = k >= 1 and dr[k] == side and dr[k - 1] == -side and line[k] is not None
    return dict(st_flip=int(ok))


def custom_stop(ctx, i, side):
    dr, line = _supertrend(ctx)
    return line[len(ctx.hist5) + i]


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
