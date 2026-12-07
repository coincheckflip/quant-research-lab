# -*- coding: utf-8 -*-
"""
y057_g20b_touch08_cleanwick_delay5b — G20b(재제출) y045 를 한 봉(5분) 늦게 진입 — y056 은 템플릿의 '진입 불가' 처리 오류로 실행 중 중단돼 무효, 같은 규칙을 y057 로 다시 (P4: 다음 캔들 종가를 기다렸다면)

[결과 보기 전에 고정한 값]
  y045 와 같고 진입만 신호 봉 끝 +5분(= 다음 5분봉이 끝난 시점). 운영자 10/15 00:09 숏 반성 "다음 캔들 종가에 들어가지 못하고 못 참고 빨리 눌러서 평단이 안 좋았다" 의 정반대(기다렸다면)를 수치로. 확인 조건은 없음(y023 과 달리 무조건 5분 지연). G20 계열 2번째.

실행
  python research/tests/y057_g20b_touch08_cleanwick_delay5b.py --period smoke
  python research/harness.py lock research/tests/y057_g20b_touch08_cleanwick_delay5b.py "설명"
  python research/tests/y057_g20b_touch08_cleanwick_delay5b.py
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
    ("반대 꼬리 고저폭의 10% 이하", "s_bad_wick", "<=", 0.10),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "pull2": "② 의 pull_at 에서 touch 0.3%→0.6% 만 바꿈 (y036)",
    "s_bad_wick": "운영자 타점 4건 0.006·0.017·0.098·0.25 → 0.10 (y021 과 같음, 이전 해 표본 밖 확인에서 유효)",
}
META = dict(
    family="eye",
    source="G20 실행 현실성 — 진입이 신호 봉 다음 분 시가보다 늦을 때(수동 주문 지연, P4 '다음 캔들 종가를 기다렸다면') 엣지가 유지되는지",
    parent="y045",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


from datetime import timedelta
DELAY = 5
_orig_te = E.DayCtx.t_entry
E.DayCtx.t_entry = lambda self, i: _orig_te(self, i) + timedelta(minutes=DELAY)   # 진입 시각을 DELAY 분 늦춤(이 파일을 import 하는 프로세스 한정)
_RULE_ALLDAY = dict(M.RULE, t1=150, touch=0.008)


def extra_feats(ctx, i, side):
    return dict(pull2=int(M.pull_at(ctx.b5, ctx.vw, i, side, _RULE_ALLDAY) is not None))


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
