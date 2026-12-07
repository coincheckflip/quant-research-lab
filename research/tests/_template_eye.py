# -*- coding: utf-8 -*-
"""
yNNN_이름 — (가설 한 줄)                         ← '내 눈' 계열·일반 탐색 계열 공용 템플릿 (2026-10-15)

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다. 바꾸고 싶으면 새 yNNN 으로.
  아래 '고정 값' 블록과 META 가 전부다.

조건은 eye_lib.feats() 의 값 이름으로 쓴다 (뜻: research/eye/EYE_FEATURES.md).
실행
  python research/tests/yNNN_x.py --period smoke   # 잠그기 전 오류 확인 (판정 없음, 카드도 안 씀)
  python research/harness.py lock research/tests/yNNN_x.py "설명"
  python research/tests/yNNN_x.py                  # 트랙 D 판정 (full 2025-10-01~2026-09-22) + research/cards/yNNN_x.md 카드
  (클라우드 저장소: 트랙 A 는 닫혀 있어 '② 이기기' = 트랙 D 돈 기준으로 판정한다)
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
SIDES = (1, -1)                 # 1 롱, -1 숏
T0, T1 = 30, 300                # 신호 봉 시작 시각 범위(개장 후 분). 14:30 ET 이후 신규 진입 금지(모니터와 같음)
CONDS = [                       # (조건 이름, feats 값 이름, 비교, 문턱) — 예시: 이대로 두면 '② 비슷한' 진입
    ("시가 대비 유리한 방향 2%+", "s_open_move", ">=", 0.02),
    ("VWAP 유리한 쪽 3봉+", "s_vwap_run", ">=", 3),
    ("받침 꼬리 30%+", "s_rej_wick", ">=", 0.30),
]
STOP_MODE, STOP_BUF, STOP_K = "bar", 0.0, 1.0      # eye_lib.stop_price 의 mode / buf / k
SMIN, SMAX = 0.010, 0.025       # 손절 폭 최소(넓혀 줌)·최대(넘으면 패스)
TP, HOLD = 0.03, 120            # 익절 비율(None=없음) · 최대 보유 분
TOP_EXIT = None                 # 예: dict(min_gain=0.01, wick=0.45, vol=1.3, confirm=True)
MAX_PER_DAY = 2
META = dict(
    family="eye",               # "eye"(운영자 타점에서 온 것) / "explore"(일반 탐색)
    source="(어느 운영자 타점·말에서 왔는지, 또는 어떤 아이디어인지)",
    parent=None,                # 운영자 피드백으로 만든 거면 부모 가설 id
    conds=[(n, f"{k} {op} {thr}", "(이 문턱을 고른 이유 — calls_features.md 의 어느 값 근처인지)") for n, k, op, thr in CONDS],
    stop=f"{STOP_MODE} buf={STOP_BUF} k={STOP_K}, 폭 {SMIN:.1%}~{SMAX:.1%}",
    exit=f"익절 {TP} · 보유 {HOLD}분 · 꼭대기 {TOP_EXIT}",
)
# ─────────────────────────────────────────────────────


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
