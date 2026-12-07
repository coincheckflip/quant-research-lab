# -*- coding: utf-8 -*-
"""
d008_pre0900_rth1300 — 사용자 지정(2026-10-04): 프리마켓 09:00 ET 이후 + 정규장 눌림 봉 13:00 ET 까지

[결과 보기 전에 고정한 값]  ← 잠근 뒤엔 이 파일을 고치지 않는다
  ※ 주의: '프리 09시 이후'는 d006 결과(07~08시 −41R, 09시~ 8회 +2.4R)를 본 뒤 정한 값이라 이 기간 성적은 부풀려질 수 있다.
    진짜 판정은 과거 1년(x002 방식)·새 날짜 성적판.
  사용자 결정(2026-10-04): 프리마켓·정규장 매매 허용, 데이마켓·애프터마켓 제외. 변동폭 커져도 됨.
  프리마켓 규칙 (ET, 서머타임 중 KST = ET+13h):
    · 5분봉은 04:00 부터, VWAP 도 04:00 부터 계산.
    · 추세: 눌림 봉 종가가 전일 종가 대비 ±2% 이상 (프리마켓엔 시가가 없으므로 전일 종가 기준).
    · 직전 5분봉 3개가 VWAP 같은 쪽 마감 · 눌림 봉이 VWAP 0.3% 안 터치 · VWAP 같은 쪽 · 방향 맞는 봉 마감 (② 와 같은 모양).
    · 눌림 봉 시작 07:00~09:15 ET (KST 20:00~22:15). 그 전은 거래가 너무 얇아 뺀다.
    · 진입 다음 5분봉 시가, 손절 1.5~2.5%, 익절 +3%, 2시간 청산 (정규장으로 넘어가도 됨). 하루 1회.
    · 비용은 호가 차이가 큰 프리마켓이라 0.30% 로 계산 (정규장 매매는 0.15%).
  정규장: d005(10:00~15:00 눌림 봉, 15:55 전 청산). 한 계좌·포지션 하나 — 프리마켓 매매가 열려 있으면 정규장 신호는 건너뜀(H.combine).
  왜: 진입 기회를 늘리는 가장 큰 남은 시간대. 반대 근거: 예전 매매 기록에서 프리마켓 손실이 컸다(얇은 호가·급변).
"""
import argparse
import csv
import importlib.util
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness as H  # noqa: E402

M = H.M

TP = 0.03
HOLD_MIN = 120
SMIN, SMAX = 0.015, 0.025
COST_PRE = 0.0030
PRE_START, WIN_A, WIN_B = 240, 540, 560      # 04:00 부터 봉, 눌림 봉 09:00~09:20 (ET 분)
MOVE, TOUCH, N_ABOVE = 0.02, 0.003, 3

_ext = None


def ext_days():
    """프리마켓(04:00~09:29) + 정규장 1분봉, ET 날짜별. 봉 시각 보정은 harness 와 같은 방식."""
    global _ext
    if _ext is None:
        path = H.DATA / "SOXL_1m.csv"
        shift = M.detect_shift_csv(path)[0] or 0
        out = {}
        with open(path, newline="", encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                ts = M.parse_ts(r.get("ts_utc") or r.get("timestamp"))
                if ts is None:
                    continue
                t = ts + timedelta(minutes=shift)
                d, mm = M.et_min(t)
                if PRE_START <= mm < M.CLOSE_M:
                    try:
                        out.setdefault(d, []).append((t, float(r["open"]), float(r["high"]), float(r["low"]),
                                                      float(r["close"]), float(r.get("volume") or 0)))
                    except (ValueError, KeyError):
                        pass
        for d in out:
            out[d].sort()
        _ext = out
    return _ext


def load_d001():
    p = Path(__file__).resolve().parent / "d001_pc_union_tp3.py"
    spec = importlib.util.spec_from_file_location("d001_pc_union_tp3", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def pre_bars(b1, d):
    """프리마켓 5분봉 (04:00 기준 정렬)"""
    bk = {}
    for t, o, h, l, c, v in b1:
        _, mm = M.et_min(t)
        if not (PRE_START <= mm < M.OPEN_M):
            continue
        k = (mm - PRE_START) // 5
        b = bk.get(k)
        if b is None:
            bk[k] = [o, h, l, c, v]
        else:
            b[1], b[2], b[3], b[4] = max(b[1], h), min(b[2], l), c, b[4] + v
    return [dict(m=PRE_START + k * 5, o=b[0], h=b[1], l=b[2], c=b[3], v=b[4]) for k, b in sorted(bk.items())]


def pre_trades(by_rth, days):
    ext = ext_days()
    d1 = load_d001()
    out = []
    for d in days:
        b1 = ext.get(d)
        pc = d1.prev_close(d, by_rth)
        if not b1 or pc is None:
            continue
        b5 = pre_bars(b1, d)
        pv = vv = 0.0
        vw = []
        for b in b5:
            pv += (b["h"] + b["l"] + b["c"]) / 3 * b["v"]
            vv += b["v"]
            vw.append(pv / vv if vv > 0 else float("nan"))
        done = False
        for i in range(N_ABOVE, len(b5) - 1):
            b = b5[i]
            if not (WIN_A <= b["m"] <= WIN_B) or vw[i] != vw[i]:
                continue
            for side in (1, -1):
                if (b["c"] / pc - 1) * side < MOVE:
                    continue
                if not all((b5[k]["c"] - vw[k]) * side > 0 for k in range(i - N_ABOVE, i)):
                    continue
                touched = b["l"] <= vw[i] * (1 + TOUCH) if side > 0 else b["h"] >= vw[i] * (1 - TOUCH)
                if not (touched and (b["c"] - vw[i]) * side > 0 and (b["c"] - b["o"]) * side > 0):
                    continue
                ref = b["l"] if side > 0 else b["h"]
                t_entry = (datetime(d.year, d.month, d.day, tzinfo=M.ET) + timedelta(minutes=b["m"] + 5)).astimezone(M.UTC)
                first = [x for x in b1 if x[0] >= t_entry]
                if not first:
                    break
                e0 = first[0][1]
                sd = (e0 - ref) / e0 if side > 0 else (ref - e0) / e0
                if sd <= 0 or sd > SMAX:
                    done = True
                    break
                sd = max(sd, SMIN)
                st, e, R, tx, why = H.track(b1, t_entry, side, sd, tp=TP, hold=HOLD_MIN, cost=COST_PRE)
                if st == "closed":
                    out.append(dict(date=d, R=R, side=side, why=why, m=b["m"] - M.OPEN_M, sd=sd,
                                    t_in=t_entry, t_out=tx, pre=True))
                done = True
                break
            if done:
                break
    return out


def load_d005():
    p = Path(__file__).resolve().parent / "d005_pc_union_allday.py"
    spec = importlib.util.spec_from_file_location("d005_pc_union_allday", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run(by_day, days):
    pre = pre_trades(by_day, days)
    m5 = load_d005()
    m5.RULE_ALLDAY = dict(M.RULE, t1=210)      # 정규장 눌림 봉 13:00 ET 까지
    rth = m5.run(by_day, days)
    return H.combine(pre, rth)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", default="full", choices=["smoke", "full"])
    a = ap.parse_args()
    if a.period != "smoke":
        H.guard(__file__)
    by_day, days = H.data(a.period)
    tr = run(by_day, days)
    if a.period == "smoke":
        print(f"smoke {len(days)}일 {len(tr)}회", [(str(t['date']), t.get('pre', False), t['why'], round(t['R'], 2)) for t in tr])
    else:
        H.judge(__file__, a.period, tr, track="D")
