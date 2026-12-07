# -*- coding: utf-8 -*-
"""
y067_f24_triple_bottom_ctx — F24 삼중바닥 롱 + 맥락(VWAP 위·시가 +2% 이상 상승일) (y067 의 맥락 변형)

[결과 보기 전에 고정한 값]
  운영자 피드백(2026-10-16 02:11 KST): 10/15 ET 12:00~13:10, 시가 대비 +4.5%·VWAP 위에서 같은 저점대를 세 번 찍은 자리는 숏이 아니라 롱 진입 타점.
  롱만. 최근 37봉 최저가 L 을 기준으로 L×1.004 이내 저점을 서로 3봉 이상 떨어져 3번 이상 건드림(현재 봉이 마지막 접촉), 접촉 사이 반등 ≥0.5%. 신호 봉 시작 30~300분. 손절 L −0.2% (폭 1.0~2.5%), 익절 3% · 120분, 하루 2회. y067 에 맥락 두 조건을 더한다: 시가 대비 ≥ +2.0%(s_open_move ≥ 0.02, 운영자 장면 +4.5% 의 절반 이하로 사전 고정) 이고 종가가 VWAP 위(s_vwap_dist > 0). 이 숫자는 y067 결과 보기 전 고정, 이번 변형 외에 숫자 변경 없음. 계열(삼중바닥) 두 번째 이름.

실행
  python research/tests/y067_f24_triple_bottom_ctx.py --period smoke
  python research/harness.py lock research/tests/y067_f24_triple_bottom_ctx.py "설명"
  python research/tests/y067_f24_triple_bottom_ctx.py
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
SIDES = (1,)
T0, T1 = 30, 300
CONDS = [
    ("삼중바닥(저점대 3회 접촉)", "tb", "==", 1),
    ("시가 대비 +2% 이상 상승일", "s_open_move", ">=", 0.02),
    ("VWAP 위", "s_vwap_dist", ">", 0.0),
]
STOP_MODE, STOP_BUF, STOP_K = "custom", 0.0, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "s_open_move": "운영자 장면: 시가 대비 +4.5% 상승일 (그 절반 이하로 사전 고정)",
    "s_vwap_dist": "운영자 장면: VWAP 위",
    "tb": "운영자 피드백 10/16 02:11 KST — 같은 저점대 3회, 허용폭 0.4%·간격 3봉·사이 반등 0.5%",
}
META = dict(
    family="eye",
    source="운영자 피드백 2026-10-16 02:11 KST ① — 삼중바닥 롱 + 맥락",
    parent="y064",
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE} buf={STOP_BUF}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────



def triple_bottom(ctx, i, tol=0.004, win=36, gap=3, bounce=0.005):
    """최근 win+1 봉 최저가 L, L×(1+tol) 이내 저점을 서로 gap 봉 이상 떨어져 3번 이상 건드림(현재 봉 포함), 건드린 사이 반등 ≥ bounce"""
    b5 = ctx.b5
    seg = b5[max(0, i - win):i + 1]
    L = min(x["l"] for x in seg)
    idx = [j for j, x in enumerate(seg) if x["l"] <= L * (1 + tol)]
    touches = []
    for j in idx:
        if not touches or j - touches[-1] >= gap:
            touches.append(j)
    cur = len(seg) - 1
    if len(touches) < 3 or touches[-1] != cur and cur not in idx:
        return dict(tb=0)
    # 현재 봉이 세 번째(이상) 접촉이어야 함
    if cur not in idx:
        return dict(tb=0)
    ok = True
    for a, b in zip(touches[:-1], touches[1:]):
        mid = seg[a:b + 1]
        if max(x["h"] for x in mid) / L - 1 < bounce:
            ok = False
    return dict(tb=int(ok), tb_L=L, tb_n=len(touches))


def extra_feats(ctx, i, side):
    return triple_bottom(ctx, i)


def custom_stop(ctx, i, side):
    f = triple_bottom(ctx, i)
    return f["tb_L"] * 0.998 if f.get("tb") else None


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
