# -*- coding: utf-8 -*-
"""
x001_breadth_nvda_qqq — '② 를 다른 종목에도 쓰면 매매가 늘면서 우위가 유지되나' 탐색 시험
(설정 세션에서 직접 실행. 클라우드 루프의 h 번호와 별개로 x 번호를 쓴다.)

[결과 보기 전에 고정 · 2026-10-03 KST]
질문: ② 의 구조(추세일 · VWAP 눌림 · 다음 봉 진입)가 SOXL 밖에서도 통하나?
  → 종목마다 비용(0.15%)이 손절 폭 대비 다르게 먹히므로, 1차 판단은 '비용 0' 기준(gross) R 로 한다.

V1 ATR 비례 ② (주 시험):
  · SOXL ② 의 값(시가 대비 2%, 터치 0.3%, 손절 1.5~2.5%, 익절 3%)을 SOXL 찾기 기간 ATR 중앙값 8.41% 로 나눈 배수로 바꿔,
    종목마다 그날의 ATR(전일까지 20일 평균 정규장 고저폭, 10일 이상)에 곱한다.
    move 0.238 · touch 0.0357 · 손절 최소 0.178 · 최대 0.297 · 익절 0.357 (× ATR)
  · 나머지(10:00~12:00 눌림 봉, 직전 3봉, 다음 봉 시가 진입, 2시간 청산, 하루 1회, 방향별 첫 신호)는 ② 그대로.
  · 대상: NVDA, QQQ (지금 데이터가 있는 두 종목)
V2 (보조): NVDA 에 SOXL 의 % 값을 그대로 (배율 없음)

판단 기준 (미리 정함):
  '방향이 유망' = NVDA 또는 QQQ 중 하나라도 V1 gross 평균 R 이 찾기 ≥ +0.15R 이고 확인 ≥ +0.10R.
  유망하면 → PC 에서 변동성 큰 종목(3배 ETF·2배 개별주 ETF 등)을 더 수집해 트랙 D 로 본격 시험.
  아니면 → 종목 넓히기는 접고 다른 방향.
참고 출력(판정 안 씀): 순 R(1배 비용 / 레버리지 대용 비용: NVDA→2배 ETF, QQQ→3배 ETF 가정 시 비용 R 이 1/2·1/3),
  SOXL ② + NVDA(2배 대용) 한 계좌 합산(포지션 하나, 먼저 나온 신호, 같은 봉이면 SOXL 우선).
비교 횟수 +3 (V1 NVDA, V1 QQQ, V2 NVDA).
"""
import statistics as st
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H  # noqa: E402

M = H.M
A_S = 0.0841
K = dict(move=0.02 / A_S, touch=0.003 / A_S, smin=0.015 / A_S, smax=0.025 / A_S, tp=0.03 / A_S)
COST = 0.0015


def atr_map(sym):
    by, ds = H.all_days(sym)
    rng = {d: (max(b[2] for b in by[d]) - min(b[3] for b in by[d])) / by[d][0][1] for d in ds}
    out = {}
    for i, d in enumerate(ds):
        prev = ds[max(0, i - 20):i]
        out[d] = sum(rng[p] for p in prev) / len(prev) if len(prev) >= 10 else None
    return out


def run_sym(sym, period, scaled=True):
    by, ds_all = H.all_days(sym)
    lo, hi = H.PERIODS[period]
    ds = [d for d in ds_all if lo <= d <= hi]
    atr = atr_map(sym)
    tr = []
    for d in ds:
        a = atr.get(d)
        if scaled and a is None:
            continue
        if scaled:
            p = {k: v * a for k, v in K.items()}
        else:
            p = dict(move=0.02, touch=0.003, smin=0.015, smax=0.025, tp=0.03)
        rule = dict(M.RULE, move=p["move"], touch=p["touch"])
        b1 = by[d]
        b5 = M.rth_5m(b1, d)
        vw = M.vwap_series(b5)
        used, took = set(), False
        for i in range(len(b5) - 1):
            for side in (1, -1):
                if side in used:
                    continue
                ref = M.pull_at(b5, vw, i, side, rule)
                if ref is None:
                    continue
                used.add(side)
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET)
                           + timedelta(minutes=M.OPEN_M + b5[i]["m"] + 5)).astimezone(M.UTC)
                first = [b for b in b1 if b[0] >= t_entry]
                if not first:
                    continue
                e0 = first[0][1]
                sd = (e0 - ref) / e0 if side > 0 else (ref - e0) / e0
                if sd <= 0 or sd > p["smax"]:
                    continue
                sd = max(sd, p["smin"])
                s_, e, Rg, tx, why = H.track(b1, t_entry, side, sd, tp=p["tp"], hold=120, cost=0.0)
                if s_ != "closed":
                    continue
                tr.append(dict(sym=sym, date=d, side=side, sd=sd, Rg=Rg, why=why, t_in=t_entry, t_out=tx))
                took = True
                break
            if took:
                break
    return tr, ds


def summ(tag, R):
    if not R:
        return f"  {tag:<34}   0회"
    t = st.mean(R) / (st.stdev(R) / len(R) ** 0.5) if len(R) > 1 and st.stdev(R) > 0 else float("nan")
    return (f"  {tag:<34}{len(R):>4}회  승률 {sum(r > 0 for r in R) / len(R):>4.0%}  평균 {st.mean(R):+.2f}R"
            f"  합계 {sum(R):+6.1f}R  t {t:4.1f}")


def soxl_base(period):
    tr, ds = run_sym("SOXL", period, scaled=False)
    return tr, ds


if __name__ == "__main__":
    for period in ("disc", "hold"):
        print(f"\n===== {period} {H.PERIODS[period][0]} ~ {H.PERIODS[period][1]} =====")
        sb, _ = soxl_base(period)
        print(summ("SOXL ② (참고) gross", [t["Rg"] for t in sb]))
        print(summ("SOXL ② (참고) 순 0.15%", [t["Rg"] - COST / t["sd"] for t in sb]))
        res = {}
        for sym, lev in (("NVDA", 2), ("QQQ", 3)):
            tr, ds = run_sym(sym, period, scaled=True)
            res[sym] = (tr, lev)
            print(summ(f"V1 {sym} gross", [t["Rg"] for t in tr]))
            print(summ(f"V1 {sym} 순(1배 비용)", [t["Rg"] - COST / t["sd"] for t in tr]))
            print(summ(f"V1 {sym} 순({lev}배 ETF 대용)", [t["Rg"] - COST / (lev * t["sd"]) for t in tr]))
            if tr:
                print(f"      손절 폭 중앙 {st.median(t['sd'] for t in tr) * 100:.2f}% (1배 기준)")
        tr2, _ = run_sym("NVDA", period, scaled=False)
        print(summ("V2 NVDA (SOXL % 그대로) gross", [t["Rg"] for t in tr2]))
        print(summ("V2 NVDA 순(1배 비용)", [t["Rg"] - COST / t["sd"] for t in tr2]))
        # 한 계좌 합산: SOXL ② + NVDA V1(2배 대용), 포지션 하나
        cand = [dict(t, Rn=t["Rg"] - COST / t["sd"], pri=0) for t in sb] + \
               [dict(t, Rn=t["Rg"] - COST / (2 * t["sd"]), pri=1) for t in res["NVDA"][0]]
        cand.sort(key=lambda x: (x["t_in"], x["pri"]))
        acc, busy = [], None
        for c in cand:
            if busy is not None and c["t_in"] < busy:
                continue
            acc.append(c)
            busy = c["t_out"]
        print(summ("합산 SOXL②+NVDA(2배대용) 순", [c["Rn"] for c in acc]))
        print(f"      그중 SOXL {sum(c['sym'] == 'SOXL' for c in acc)}회 · NVDA {sum(c['sym'] == 'NVDA' for c in acc)}회")
