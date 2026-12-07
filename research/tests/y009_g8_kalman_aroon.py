# -*- coding: utf-8 -*-
"""
y009_g8_kalman_aroon — G8 칼만 기울기 부호 전환 + 아룬 같은 방향 (이미 있는 두 부품의 결합, 일반 탐색)

[결과 보기 전에 고정한 값]
  칼만선 기울기(ks)가 이번 봉에서 진입 방향으로 부호가 바뀜(직전 봉은 반대이거나 0) + 아룬(25) Up−Down 이 진입 방향 +40 이상.
  양방향 · 신호 30~300분. 손절 종가 ∓ 2×ATR14(5분봉) (폭 1.0~2.5%). 익절 3% · 120분 · 하루 2회.
  (G7 'SOXL vs 3×SOXX 괴리'는 분포만 보고 접음: 30분 괴리 표준편차 0.09%, 최대 ±0.6% 라 문턱 1% 에서는 신호 0회, 0.3% 는 비용(0.15%)과 같은 크기 → 시험 가치 없음. 매매 결과는 보지 않음.)

실행
  python research/tests/y009_g8_kalman_aroon.py --period smoke
  python research/harness.py lock research/tests/y009_g8_kalman_aroon.py "설명"
  python research/tests/y009_g8_kalman_aroon.py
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
    ("칼만 기울기 이번 봉에 진입 방향으로 전환", "kal_flip", "==", 1),
    ("아룬 진입 방향 +40 이상", "s_aroon", ">=", 40),
]
STOP_MODE, STOP_BUF, STOP_K = "atr", 0.0, 2.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
META = dict(
    family="explore",
    source="G8 현재 모니터가 '참고'로 쓰는 칼만과 실전 신호 아룬을 AND 로 결합 (운영자 PC 모니터의 두 부품)",
    parent=None,
    conds=[("칼만 기울기 이번 봉에 진입 방향으로 전환", "kal_flip == 1", "칼만 q=0.0003², r=0.0010² (모니터와 동일)"),
           ("아룬 진입 방향 +40 이상", "s_aroon >= 40", "아룬(25) Up−Down 한쪽 우세, 모니터 신호는 더 엄격 → 느슨하게 40")],
    stop=f"{STOP_MODE} k={STOP_K}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


def extra_feats(ctx, i, side):
    if i < 1:
        return {}
    return dict(kal_flip=int(ctx.ks[i] * side > 0 and ctx.ks[i - 1] * side <= 0))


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
