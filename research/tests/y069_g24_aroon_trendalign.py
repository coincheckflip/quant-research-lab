# -*- coding: utf-8 -*-
"""
y069_g24_aroon_trendalign — G24 아룬 크로스 + 추세 정렬(VWAP 같은 쪽 · 시가 대비 같은 방향 +1% 이상), 양방향

[결과 보기 전에 고정한 값]
  아룬 기준선: 롱 = Up 이 Down 위로 교차 & Up ≥ 70, 숏 = Down 이 Up 위로 교차 & Down ≥ 70 (N=25, 5분봉, 전일 봉 포함, 직전 봉은 교차 전). 신호 봉 시작 30~300분, 다음 봉 시가 진입. 손절 신호 봉 극값 1.5~2.5%, 익절 3% · 120분, 하루 2회 (② 와 같은 청산 — 실전 아룬 청산 규칙은 이 연구소 저장소에 없어 ② 와 맞춤). y066 에 두 조건을 더한다: 종가가 VWAP 의 신호 방향 쪽(s_vwap_dist ≥ 0) 이고 시가 대비 신호 방향으로 ≥ 1.0%(s_open_move ≥ 0.01). 숫자는 결과 보기 전 고정, 사후 조정 없음. 부모 y066.

실행
  python research/tests/y069_g24_aroon_trendalign.py --period smoke
  python research/harness.py lock research/tests/y069_g24_aroon_trendalign.py "설명"
  python research/tests/y069_g24_aroon_trendalign.py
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
    ("VWAP 같은 쪽", "s_vwap_dist", ">=", 0.0),
    ("시가 대비 같은 방향 +1% 이상", "s_open_move", ">=", 0.01),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0
SMIN, SMAX = 0.015, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_vwap_dist": "추세 정렬 — 신호 방향이 VWAP 쪽",
    "s_open_move": "추세 정렬 — 오늘 이미 신호 방향으로 1% 이상 움직인 날",
    "ar": "모니터 아룬(25) 정의, 운영자가 쓰는 신호",
}
META = dict(
    family="eye",
    source="G24 아룬 기준선 — 운영자 피드백(10/16 02:11 KST) 아룬 숏의 상대 비교용",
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
