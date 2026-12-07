# -*- coding: utf-8 -*-
"""
y070_f26_aroon_tiefirst — F26 아룬(25) 동률이면 가장 '오래된' 봉을 극값으로 센다 (운영자 피드백: aroon_val 이 재시험을 신저가로 셈)

[결과 보기 전에 고정한 값]
  y066 과 같은 아룬 크로스 정의지만 Up/Down 의 '극값이 나온 봉' 을 고를 때 최고가·최저가가 같은 봉이 여럿이면 가장 오래된 봉을 쓴다(모니터는 가장 최근 봉). 재시험이 Down 을 100 으로 리셋하지 못하게 하는 것. 다른 숫자는 y066 과 동일. 부모 y066.
  기준: 롱 = Up 이 Down 위로 교차 & Up ≥ 70, 숏 = Down 이 Up 위로 교차 & Down ≥ 70 (N=25, 5분봉, 전일 봉 포함, 직전 봉은 교차 전). 신호 봉 시작 30~300분, 다음 봉 시가 진입. 손절 신호 봉 극값 1.5~2.5%, 익절 3% · 120분, 하루 2회 (② 와 같은 청산 — 실전 아룬 청산 규칙은 이 연구소 저장소에 없어 ② 와 맞춤). 비교 기준으로 y065 와 쌍.

실행
  python research/tests/y070_f26_aroon_tiefirst.py --period smoke
  python research/harness.py lock research/tests/y070_f26_aroon_tiefirst.py "설명"
  python research/tests/y070_f26_aroon_tiefirst.py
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
    ("아룬 크로스 성립", "ar", "==", 1),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "ar": "아룬(25) 크로스 — 동률은 가장 오래된 봉(운영자 피드백 ②의 정의판)",
}
META = dict(
    family="eye",
    source="운영자 피드백 2026-10-16 02:11 KST ② — aroon_val 동률 정의 변경",
    parent="y066",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE} buf={STOP_BUF}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


import eye_lib as _EL


def _arr(ctx):
    return ctx.hist5 + ctx.b5


def _av_first(h, l, i, n):
    if i < n:
        return None
    wh, wl = h[i - n:i + 1], l[i - n:i + 1]
    mh, ml = max(wh), min(wl)
    since_h = n - min(k for k, v in enumerate(wh) if v == mh)
    since_l = n - min(k for k, v in enumerate(wl) if v == ml)
    return 100.0 * (n - since_h) / n, 100.0 * (n - since_l) / n


def aroon_cross(ctx, i, side, n=25):
    """모니터 아룬(25): 롱 = Up 이 Down 위로 교차 & Up ≥ 70, 숏 = Down 이 Up 위로 교차 & Down ≥ 70 (직전 봉은 교차 전)"""
    seq = _arr(ctx)
    k = len(ctx.hist5) + i
    h, l = [x["h"] for x in seq], [x["l"] for x in seq]
    a, p = _av_first(h, l, k, n), _av_first(h, l, k - 1, n)
    if not a or not p:
        return 0
    up, dn = a; pu, pd = p
    if side > 0:
        return int(up >= 70 and up > dn and pu <= pd)
    return int(dn >= 70 and dn > up and pd <= pu)


def extra_feats(ctx, i, side):
    return dict(ar=aroon_cross(ctx, i, side))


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
