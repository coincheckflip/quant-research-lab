# -*- coding: utf-8 -*-
"""
y071_f27_aroon_closebreak — F27 아룬(25) 크로스 + 종가가 직전 24봉 극값을 실제로 돌파 (재시험 배제를 '돌파 확인' 으로)

[결과 보기 전에 고정한 값]
  y066 의 아룬 크로스에 다음 한 조건만 더한다: 숏이면 신호 봉 종가 < 직전 24봉 최저가(꼬리가 아니라 종가가 새 저점), 롱이면 종가 > 직전 24봉 최고가. 운영자 피드백: 같은 저점대 재시험은 새로 깬 게 아니다 → 종가로 깬 것만 인정. 부모 y066.
  기준: 롱 = Up 이 Down 위로 교차 & Up ≥ 70, 숏 = Down 이 Up 위로 교차 & Down ≥ 70 (N=25, 5분봉, 전일 봉 포함, 직전 봉은 교차 전). 신호 봉 시작 30~300분, 다음 봉 시가 진입. 손절 신호 봉 극값 1.5~2.5%, 익절 3% · 120분, 하루 2회 (② 와 같은 청산 — 실전 아룬 청산 규칙은 이 연구소 저장소에 없어 ② 와 맞춤). 비교 기준으로 y065 와 쌍.

실행
  python research/tests/y071_f27_aroon_closebreak.py --period smoke
  python research/harness.py lock research/tests/y071_f27_aroon_closebreak.py "설명"
  python research/tests/y071_f27_aroon_closebreak.py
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
    ("종가가 직전 24봉 극값 돌파", "brk", "==", 1),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "brk": "운영자 피드백 ② — 재시험 아닌 실제 신저가·신고가(종가 기준)",
    "ar": "모니터 아룬(25) 정의, 운영자가 쓰는 신호",
}
META = dict(
    family="eye",
    source="운영자 피드백 2026-10-16 02:11 KST ② — 종가 돌파 확인",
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


def close_break(ctx, i, side, win=24):
    seq = _arr(ctx)
    k = len(ctx.hist5) + i
    prev = seq[max(0, k - win):k]
    if len(prev) < win:
        return 0
    c = seq[k]["c"]
    if side > 0:
        return int(c > max(x["h"] for x in prev))
    return int(c < min(x["l"] for x in prev))


def extra_feats(ctx, i, side):
    return dict(ar=aroon_cross(ctx, i, side), brk=close_break(ctx, i, side))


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
