# -*- coding: utf-8 -*-
"""
y065_f22_aroon_short_noretest — F22 아룬 숏 거르기: 같은 저점대를 이미 건드린 적 있으면(재시험) 숏 금지 (운영자 피드백 ②)

[결과 보기 전에 고정한 값]
  운영자 피드백(2026-10-16 02:11 KST): 아룬 숏 02:05 진입은 '바닥 세 번 찍은' 재시험인데 aroon_val 은 같은 값이면 가장 최근 봉을 저점으로 세므로 재시험이 신저가처럼 보인다 → 저점을 새로 깬 게 아니면 숏 금지.
  숏만. y066 의 숏 신호(아룬 Down 크로스 ≥70)에 다음 조건을 더한다: 최근 26봉 최저가 ×1.004 이내를 서로 3봉 이상 떨어져 건드린 횟수(touches) ≤ 1 (= 현재 저점이 처음 건드린 새 저점). 0.4% 허용폭은 5분봉 한 봉 폭의 절반 정도로 사전 고정. 나머지 y066 과 같음.

실행
  python research/tests/y065_f22_aroon_short_noretest.py --period smoke
  python research/harness.py lock research/tests/y065_f22_aroon_short_noretest.py "설명"
  python research/tests/y065_f22_aroon_short_noretest.py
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
    ("아룬 숏 크로스", "ar", "==", 1),
    ("저점대를 처음 건드림(재시험 아님)", "touches", "<=", 1),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "ar": "y066 과 같음",
    "touches": "운영자 피드백: 같은 저점대 재시험(≥2회 접촉)이면 숏 금지 — 허용폭 0.4%, 3봉 이상 간격",
}
META = dict(
    family="eye",
    source="운영자 피드백 2026-10-16 02:11 KST ② — 아룬 숏 재시험 거르기",
    parent="y066",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE} buf={STOP_BUF}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


import eye_lib as _EL


def _arr(ctx):
    return ctx.hist5 + ctx.b5


def aroon_cross(ctx, i, side, n=25):
    """모니터 아룬(25): 롱 = Up 이 Down 위로 교차 & Up ≥ 70, 숏 = Down 이 Up 위로 교차 & Down ≥ 70 (직전 봉은 교차 전)"""
    seq = _arr(ctx)
    k = len(ctx.hist5) + i
    h, l = [x["h"] for x in seq], [x["l"] for x in seq]
    a, p = _EL.aroon_val(h, l, k, n), _EL.aroon_val(h, l, k - 1, n)
    if not a or not p:
        return 0
    up, dn = a; pu, pd = p
    if side > 0:
        return int(up >= 70 and up > dn and pu <= pd)
    return int(dn >= 70 and dn > up and pd <= pu)


def retest_touches(ctx, i, tol=0.004, win=25, gap=3):
    """아룬 숏의 '저점' 근처(최저가 ×(1+tol) 이내)를 서로 gap 봉 이상 떨어져 건드린 횟수 (현재 봉 포함, 최근 win+1 봉)"""
    seq = _arr(ctx)
    k = len(ctx.hist5) + i
    seg = seq[max(0, k - win):k + 1]
    lo = min(x["l"] for x in seg)
    idx = [j for j, x in enumerate(seg) if x["l"] <= lo * (1 + tol)]
    cnt, last = 0, -99
    for j in idx:
        if j - last >= gap:
            cnt += 1; last = j
    return cnt


def extra_feats(ctx, i, side):
    return dict(ar=aroon_cross(ctx, i, side), touches=retest_touches(ctx, i) if side < 0 else 0)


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
