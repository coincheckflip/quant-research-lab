# -*- coding: utf-8 -*-
"""
y005_f5_noise_break — F5 잡음(횡보) 끝, 방향 확인 돌파 (P3, box12 1.5%)

[결과 보기 전에 고정한 값]
  운영자 10/15 00:09 숏: "횡보 중 잡음 구간에서 손절만 하다가 마지막에 방향성을 보고 잡은 숏".
  (이 타점은 데이터가 아직 불완전해 부품 값을 못 뽑았다 → 문턱은 일반 감각 + 큐 문서 값)
  · 직전 12봉(60분) 폭 box12 ≤ 1.5% (횡보)
  · 신호 봉 종가가 직전 12봉 고(저)점을 넘음: s_break12 > 0
  · 거래량 vol6 ≥ 1.3 (직전 6봉 평균 대비)
  · VWAP 진입 쪽: s_vwap_dist > 0
  손절: 박스 반대편 끝(직전 12봉 저(고)점) (폭 1.0~2.5%). 익절 3% · 120분 · 하루 2회 · 양방향.

실행
  python research/tests/y005_f5_noise_break.py --period smoke
  python research/harness.py lock research/tests/y005_f5_noise_break.py "설명"
  python research/tests/y005_f5_noise_break.py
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
T0, T1 = 60, 300                # 직전 12봉(60분) 박스가 필요하므로 개장 60분 뒤부터
CONDS = [
    ("직전 12봉 횡보 폭 1.5% 이하", "box12", "<=", 0.015),
    ("종가로 박스 돌파", "s_break12", ">", 0.0),
    ("거래량 직전6봉×1.3", "vol6", ">=", 1.3),
    ("VWAP 진입 쪽", "s_vwap_dist", ">", 0.0),
]
STOP_MODE, STOP_BUF, STOP_K = "custom", 0.0, 1.0
SMIN, SMAX = 0.010, 0.025
TP, HOLD = 0.03, 120
TOP_EXIT = None
MAX_PER_DAY = 2
WHY = {
    "box12": "큐 문서 값 1.5% (운영자 10/15 00:09 타점은 부품 값 미확보) — 별도 변형: 1.0% / 2.5%",
    "s_break12": "방향 확인 = 종가로 박스 밖 (운영자 '마지막에 방향성을 보고')",
    "vol6": "꼭대기 신호 때 본 1.3~1.6배와 같은 감각 (10/15 00:40 거래량 1.6배)",
    "s_vwap_dist": "② 와 같은 VWAP 방향 필터",
}
META = dict(
    family="eye",
    source="P3 '횡보 중 잡음 구간에서 손절만 하다가 마지막에 방향성을 보고 잡은 숏' (10/15 00:09)",
    parent=None,
    conds=[(n, f"{k} {op} {thr}", WHY[k]) for n, k, op, thr in CONDS],
    stop="박스 반대편 끝(직전 12봉 저/고), 폭 1.0%~2.5%",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


def custom_stop(ctx, i, side):
    if i < 12:
        return None
    seg = ctx.b5[i - 12:i]
    return min(x["l"] for x in seg) if side > 0 else max(x["h"] for x in seg)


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
