# -*- coding: utf-8 -*-
"""
combo_lab.py — ② 를 이기기 위한 4가지 (2026-10-07 사용자 결정 순서: 1 짝 붙이기 → 2 청산 바꾸기 → 3 프리·애프터 → 5 숏 비대칭)

[결과 보기 전에 고정한 것]  ← 아래 목록·규칙은 결과를 본 뒤 고치지 않는다
공통: oos 2025-04-01 ~ 2026-09-22 · 비용 왕복 0.08% · 엔진 부품(engine/parts.py) 그대로 써서 매매마다 진입·청산 시각을 뽑는다.
      ② = PB2 · 시장가 · BAR2 손절(신호 봉 끝 1.5~2.5%) · 익절 3%/120분 (엔진 기준선, 124회 +29.8R 재현 확인).
판정(사용자 2026-10-07): 매매 ≥110 · 합계 > ② +29.8R · 평균 > 0 · 낙폭 ≥ −16R · 계좌 3배 복리 > ② .

1) 짝 붙이기 — ② + 짝 하나(또는 다섯 모두). 짝 후보(미리 고정, 각자 엔진·트랙J 에서 따로 좋았던 것):
     AROON_EMA(트랙 J: 아룬25 교차 + EMA50 기울기 · 손절1% · 익절3% · 120분) · WEDGE_3PUSH|TP3_120 · AVBR_PDH15|TP3_120 ·
     KF_X_F|TRAIL_ATR · LIQ_SWEEP|TP3_120  (짝들은 모두 시장가·BAR2 손절, AROON_EMA 만 손절 1%)
   합치는 법: 시간순으로, 이미 포지션이 있으면 건너뜀(한 번에 하나). 규칙마다 하루 1번. 하루 합계 최대 2번(A) / 제한 없음(B).
2) ② 청산 바꾸기 (진입은 ② 그대로):
     TP3(기준) · S1(손절 1% 고정·익절 3%·120분) · NP30(30분 안에 +0.5% 못 가면 나감) · HALF(+1.5% 에서 절반 익절 → 남은 절반 손절 본전 · 고점 대비 1% 추적 · 최대 180분)
     · TP4(익절 4%·180분) · LIM_S1(지정가 −0.1%·15분 + 손절 1% · 익절 3% · 120분)
3) 프리마켓·애프터 ② — 하루 = 정규장 밖. ② 신호 구조(시가 대비 2% 이동 + VWAP 위 3봉 + VWAP±0.3% 터치 + 양봉, 손절 봉 끝 1.5~2.5%, 익절 3%, 120분)를
     프리(04:00~09:30, 신호 04:30~08:30, 시가 = 04:00 첫 봉, VWAP 04:00 부터) · 애프터(16:00~20:00, 신호 16:30~19:00, 시가 = 16:00 첫 봉)에 그대로.
     기준가는 그 세션 시가 또는 전일 정규장 종가(② 의 d001 처럼 둘 다). 보유는 세션을 넘어가도 됨(비트겟 24시간). 정규장 ② 와 합친 줄도.
5) 숏 비대칭 ②: A1 숏 문턱 1.5%(롱 2%) · A2 롱은 50일선 위에서만(숏은 늘) · A3 숏만 · A4 롱 2.5% / 숏 1.5% · A5 = A1 + A2.
복리: 1회 위험 2% · 계좌 3배 · 4배.  사용(SOXL_cloud 폴더, 토큰 안 씀): python research/tools/combo_lab.py
결과: research/reports/combo_lab.md
"""
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

RES = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RES), str(RES / "tools")]
from engine import data as ED      # noqa: E402
from engine import parts as P      # noqa: E402
import aroon_lab as AL             # noqa: E402

M = P.M
COST = 0.0008
OOS_A, OOS_B, FRONT_B = date(2025, 4, 1), date(2026, 9, 22), date(2025, 10, 1)


# ── 공용 ───────────────────────────────────────────────
def stats(R):
    R = np.asarray(R, float)
    if len(R) == 0:
        return dict(n=0, sum=0.0, mean=0.0, wr=0.0, dd=0.0, t=float("nan"))
    cum = np.cumsum(R)
    dd = float((cum - np.maximum.accumulate(np.r_[0, cum])[1:]).min())
    t = float(R.mean() / (R.std(ddof=1) / math.sqrt(len(R)))) if len(R) > 2 and R.std() > 0 else float("nan")
    return dict(n=len(R), sum=float(R.sum()), mean=float(R.mean()), wr=float((R > 0).mean()), dd=dd, t=t)


def account(tr, mode):
    eq = pk = 15_000_000.0
    mdd = 0.0
    for t in sorted(tr, key=lambda x: (x["d"], x["m_in"])):
        eq *= (1 + 0.02 * t["R"]) if mode == "2%" else (1 + mode * t["ret"])
        eq = max(eq, 0.0)
        pk = max(pk, eq)
        mdd = min(mdd, eq / pk - 1 if pk > 0 else -1)
    return eq, mdd


def line(name, tr, base=None):
    o = [t for t in tr if OOS_A <= t["d"] <= OOS_B]
    s = stats([t["R"] for t in o])
    f = stats([t["R"] for t in o if t["d"] < FRONT_B])["sum"]
    b = stats([t["R"] for t in o if t["d"] >= FRONT_B])["sum"]
    e2, m2 = account(o, "2%")
    e3, m3 = account(o, 3)
    e4, m4 = account(o, 4)
    ok = base and s["n"] >= 110 and s["sum"] > base[0] and s["mean"] > 0 and s["dd"] >= -16 and e3 > base[1]
    return (f"| {name} | {s['n']} | {s['wr']:.0%} | {s['sum']:+.1f}R | {s['mean']:+.3f} | {s['dd']:+.1f}R | {f:+.1f} / {b:+.1f} | "
            f"{e2 / 1e4:,.0f}만({m2:+.0%}) | {e3 / 1e4:,.0f}만({m3:+.0%}) | {e4 / 1e4:,.0f}만({m4:+.0%}) | {'○' if ok else ''} |"), (s["sum"], e3)


HEAD = ["| 규칙 | 매매 | 승률 | 합계 | 평균 | 낙폭 | 앞 / 뒤 | 2% 위험 복리 | 3배 복리 | 4배 복리 | 기준 |", "|---|---|---|---|---|---|---|---|---|---|---|"]


# ── 엔진 매매 뽑기 (정규장) ───────────────────────────────
def first_sig(sigs):
    if not sigs:
        return None
    s, (i5, ref) = min(sigs.items(), key=lambda kv: kv[1][0])
    return s, i5, ref


def eng_trade(D, sig, ex="MKT", st="BAR2", exit_name="TP3_120"):
    if sig is None:
        return None
    s, i5, ref = sig
    f = P.fill(D, i5, s, ex)
    if f is None:
        return None
    j, px = f
    sd = P.stop_sd(D, i5, s, px, ref, st)
    if sd is None:
        return None
    res = P.sim(D, j, px, s, sd, i5)
    if not res:
        return None
    R, m_out = res[exit_name]
    return dict(d=D.d, m_in=int(D.m[j]), m_out=int(m_out), side=s, R=float(R), ret=float(R) * sd, sd=sd)


def custom_exit(D, j, e, s, sd, kind):
    """② 진입 뒤 새 청산들. 반환 (R, 청산 분)."""
    o, h, l, c, m = D.o, D.h, D.l, D.c, D.m
    end = int(np.searchsorted(m, 385))
    if kind == "S1":
        sd, tp, hold = 0.010, 0.03, 120
    elif kind == "TP4":
        tp, hold = 0.04, 180
    else:
        tp, hold = 0.03, 120 if kind == "NP30" else 180
    stp, tgt = e * (1 - s * sd), e * (1 + s * tp)
    t_end = m[j] + hold
    half_done, best, k, np_checked = False, e, j, False
    for k in range(j, end):
        if m[k] >= t_end:
            r = s * (o[k] / e - 1)
            return ((0.5 * 0.015 + 0.5 * r) if half_done else r) - COST, int(m[k]), sd
        if (l[k] <= stp) if s > 0 else (h[k] >= stp):
            px = stp if k == j else (min(o[k], stp) if s > 0 else max(o[k], stp))
            r = s * (px / e - 1)
            return ((0.5 * 0.015 + 0.5 * r) if half_done else r) - COST, int(m[k]), sd
        if kind != "HALF" and ((h[k] >= tgt) if s > 0 else (l[k] <= tgt)):
            return tp - COST, int(m[k]), sd
        if kind == "NP30" and m[k] - m[j] >= 30 and not np_checked:
            np_checked = True
            fav = (h[j:k + 1].max() / e - 1) if s > 0 else (1 - l[j:k + 1].min() / e)
            if fav < 0.005:
                return s * (c[k] / e - 1) - COST, int(m[k]), sd
        if kind == "HALF":
            if not half_done and ((h[k] >= e * 1.015) if s > 0 else (l[k] <= e * 0.985)):
                half_done, stp = True, e
            if half_done:
                best = max(best, c[k]) if s > 0 else min(best, c[k])
                stp = max(stp, best * 0.99) if s > 0 else min(stp, best * 1.01)
    r = s * (c[end - 1] / e - 1)
    return ((0.5 * 0.015 + 0.5 * r) if half_done else r) - COST, int(m[end - 1]), sd


def pb2_sig(D, move=0.02, move_short=None, long_ok=True, short_ok=True, anchor=False):
    rule = dict(M.RULE, t0=P.SIG_A, t1=150, move=move)
    if move_short is not None:
        rule["move_short"] = move_short
    rule_pc = dict(rule, anchor="pc", pc=D.ctx["pc"])
    vw = list(D.b5["vw"])
    sides = [x for x, ok in ((1, long_ok), (-1, short_ok)) if ok]

    def t(i, s):
        if s not in sides:
            return None
        r = M.pull_at(D.b5list, vw, i, s, rule)
        if r is None and anchor:
            r = M.pull_at(D.b5list, vw, i, s, rule_pc)
        return r
    return first_sig(P._first(D, t))


def combine(lists, max_day):
    allt = sorted([dict(t, src=k) for k, tr in lists.items() for t in tr], key=lambda x: (x["d"], x["m_in"]))
    out, busy, cnt, used = [], {}, {}, set()
    for t in allt:
        d = t["d"]
        if busy.get(d, -10 ** 9) >= t["m_in"] or (d, t["src"]) in used or cnt.get(d, 0) >= max_day:
            continue
        out.append(t)
        busy[d], cnt[d] = t["m_out"], cnt.get(d, 0) + 1
        used.add((d, t["src"]))
    return out


# ── 3) 프리·애프터 ② ────────────────────────────────────
def ext_trades(csv, sess):
    df = pd.read_csv(csv, usecols=["ts_utc", "open", "high", "low", "close", "volume"])
    st = pd.to_datetime(df["ts_utc"], utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df = df.assign(d=st.dt.date, mm=st.dt.hour * 60 + st.dt.minute)
    a, b, s0, s1 = (240, 570, 30, 270) if sess == "pre" else (960, 1200, 30, 180)
    rth = df[(df.mm >= 570) & (df.mm < 960)].groupby("d")["close"].last()
    out = []
    days = sorted(df["d"].unique())
    g = {d: x for d, x in df.groupby("d")}
    for k, d in enumerate(days):
        x = g[d]
        # 보유는 세션을 넘어가도 됨 → 세션 시작부터 그날 끝까지 1분봉
        full = x[x.mm >= a].sort_values("mm")
        sx = full[full.mm < b]
        if len(sx) < 60:
            continue
        prev = [p for p in days[:k] if p in rth.index]
        pc = float(rth[prev[-1]]) if (sess == "pre" and prev) else (float(rth[d]) if (sess == "post" and d in rth.index) else None)
        o, h, l, c, v, mm = (full[q].to_numpy(float) for q in ("open", "high", "low", "close", "volume", "mm"))
        m = (mm - a).astype(int)
        ns = len(sx)
        tp = (h + l + c) / 3
        cv = np.cumsum(v[:ns])
        vw1 = np.where(cv > 0, np.cumsum(tp[:ns] * v[:ns]) / np.maximum(cv, 1), c[:ns])
        gidx = m[:ns] // 5
        b5, vw = [], []
        for q in np.unique(gidx):
            s_ = np.flatnonzero(gidx == q)
            b5.append(dict(o=o[s_[0]], h=h[s_].max(), l=l[s_].min(), c=c[s_[-1]], m=int(q * 5)))
            vw.append(vw1[s_[-1]])
        rule = dict(M.RULE, t0=s0, t1=s1)
        rules = [rule] + ([dict(rule, anchor="pc", pc=pc)] if pc else [])
        sig = None
        for i in range(len(b5) - 1):
            for side in (1, -1):
                for r_ in rules:
                    ref = M.pull_at(b5, vw, i, side, r_)
                    if ref is not None:
                        sig = (side, i, ref)
                        break
                if sig:
                    break
            if sig:
                break
        if not sig:
            continue
        side, i, ref = sig
        t_in = b5[i]["m"] + 5
        j = int(np.searchsorted(m, t_in))
        if j >= len(m):
            continue
        e = o[j]
        sd = side * (e - ref) / e
        if sd <= 0 or sd > 0.025:
            continue
        sd = max(sd, 0.015)
        stp, tgt = e * (1 - side * sd), e * (1 + side * 0.03)
        k2, px = j, None
        for k2 in range(j, len(m)):
            if m[k2] - m[j] >= 120:
                px = o[k2]; break
            if (l[k2] <= stp) if side > 0 else (h[k2] >= stp):
                px = stp if k2 == j else (min(o[k2], stp) if side > 0 else max(o[k2], stp)); break
            if (h[k2] >= tgt) if side > 0 else (l[k2] <= tgt):
                px = tgt; break
        if px is None:
            px = c[k2]
        r = side * (px / e - 1) - COST
        # 정규장 분 기준으로 바꿔 둠(합치기용): 프리는 음수, 애프터는 390 이상
        off = a - 570
        out.append(dict(d=d, m_in=int(m[j] + off), m_out=int(m[k2] + off), side=side, R=r / sd, ret=r, sd=sd))
    return out


def main():
    days = ED.build(end=OOS_B, verbose=False)
    L = ["# combo_lab — ② 를 이기기 위한 4가지 (짝 · 청산 · 프리/애프터 · 숏 비대칭)", "",
         "oos 2025-04-01 ~ 2026-09-22 · 비용 0.08% · 판정: 매매 ≥110 · 합계 > ② · 평균 > 0 · 낙폭 ≥ −16R · 3배 복리 > ② (○ 표시).",
         "여러 줄 중에서 1등을 고르면 착시 — ○ 가 나와도 새 날짜 전진 시험으로만 확정.", ""]
    T = {}
    T["②"] = [t for t in (eng_trade(D, first_sig(P.ENTRIES["PB2"](D))) for D in days) if t]
    base_line, base = line("② (기준)", T["②"])
    # ── 1) 짝
    partners = {"WEDGE_3PUSH": ("WEDGE_3PUSH", "TP3_120"), "AVBR_PDH15": ("AVBR_PDH15", "TP3_120"),
                "KF_X_F": ("KF_X_F", "TRAIL_ATR"), "LIQ_SWEEP": ("LIQ_SWEEP", "TP3_120")}
    for k, (e, ex) in partners.items():
        T[k] = [t for t in (eng_trade(D, first_sig(P.ENTRIES[e](D)), exit_name=ex) for D in days if e in P.ENTRIES) if t]
    ad = [x for x in AL.prep(AL.load(str(RES.parent / "toss_data" / "soxl_lab" / "SOXL_1m.csv"))) if x["d"] <= OOS_B]
    T["AROON_EMA"] = [dict(t, R=t["R"], ret=t["ret"]) for x in ad for t in AL.run_day(x, AL.signals(x, 25, "ema"), "F10_30", 1)]
    L += ["## 1) ② + 짝", "", *HEAD, base_line]
    for k in ("AROON_EMA", "WEDGE_3PUSH", "AVBR_PDH15", "KF_X_F", "LIQ_SWEEP"):
        L.append(line(f"{k} 단독", T[k], base)[0])
    for k in ("AROON_EMA", "WEDGE_3PUSH", "AVBR_PDH15", "KF_X_F", "LIQ_SWEEP"):
        L.append(line(f"② + {k} (하루 최대 2)", combine({"②": T["②"], k: T[k]}, 2), base)[0])
    allp = {k: T[k] for k in ("②", "AROON_EMA", "WEDGE_3PUSH", "AVBR_PDH15", "KF_X_F", "LIQ_SWEEP")}
    L.append(line("② + 짝 다섯 (하루 최대 2)", combine(allp, 2), base)[0])
    L.append(line("② + 짝 다섯 (제한 없음, 겹침만 금지)", combine(allp, 99), base)[0])
    # 상관: 같은 날 둘 다 매매한 날의 R 상관
    L += ["", "같은 날 둘 다 매매한 날의 R 상관(낮을수록 짝으로 좋음): " + " · ".join(
        f"{k} {np.corrcoef(*zip(*[(a_['R'], b_['R']) for a_ in T['②'] for b_ in T[k] if a_['d'] == b_['d']]))[0, 1]:+.2f}"
        if sum(1 for a_ in T['②'] for b_ in T[k] if a_['d'] == b_['d']) > 5 else f"{k} -" for k in ("AROON_EMA", "WEDGE_3PUSH", "AVBR_PDH15", "KF_X_F", "LIQ_SWEEP")), ""]
    # ── 2) 청산
    L += ["## 2) ② 진입 그대로 · 청산 바꾸기", "", *HEAD, base_line]
    for kind in ("S1", "NP30", "HALF", "TP4"):
        tr = []
        for D in days:
            sig = first_sig(P.ENTRIES["PB2"](D))
            if not sig:
                continue
            s, i5, ref = sig
            f = P.fill(D, i5, s, "MKT")
            if not f:
                continue
            j, px = f
            sd = P.stop_sd(D, i5, s, px, ref, "BAR2")
            if sd is None:
                continue
            r, mo, sd2 = custom_exit(D, j, px, s, sd, kind)
            tr.append(dict(d=D.d, m_in=int(D.m[j]), m_out=mo, side=s, R=r / sd2, ret=r, sd=sd2))
        T["②_" + kind] = tr
        L.append(line(f"② · {kind}", tr, base)[0])
    tr = []
    for D in days:
        sig = first_sig(P.ENTRIES["PB2"](D))
        if not sig:
            continue
        s, i5, ref = sig
        f = P.fill(D, i5, s, "LIM-0.1%")
        if not f:
            continue
        j, px = f
        r, mo, sd2 = custom_exit(D, j, px, s, 0.01, "S1")
        tr.append(dict(d=D.d, m_in=int(D.m[j]), m_out=mo, side=s, R=r / sd2, ret=r, sd=sd2))
    L.append(line("② · LIM_S1 (지정가 −0.1% + 손절 1%)", tr, base)[0])
    # ── 3) 프리·애프터
    csv = str(RES.parent / "toss_data" / "soxl_lab" / "SOXL_1m.csv")
    T["pre"], T["post"] = ext_trades(csv, "pre"), ext_trades(csv, "post")
    L += ["", "## 3) 프리마켓 · 애프터 ② (시가·전일 종가 기준 둘 다, 보유는 세션 넘어가도 됨)", "", *HEAD, base_line,
          line("프리 ② 단독", T["pre"], base)[0], line("애프터 ② 단독", T["post"], base)[0],
          line("프리 + 정규 ② (겹침 금지)", combine({"pre": T["pre"], "②": T["②"]}, 99), base)[0],
          line("프리 + 정규 + 애프터 ②", combine({"pre": T["pre"], "②": T["②"], "post": T["post"]}, 99), base)[0],
          line("정규 + 애프터 ② (프리 결과를 본 뒤 추가한 줄 — 착시 주의)", combine({"②": T["②"], "post": T["post"]}, 99), base)[0]]
    # ── 5) 숏 비대칭
    L += ["", "## 5) 숏 비대칭 ②", "", *HEAD, base_line]
    for name, kw in (("A1 숏 1.5% · 롱 2%", dict(move=0.02, move_short=0.015)),
                     ("A2 롱은 50일선 위에서만", "A2"), ("A3 숏만", dict(long_ok=False)),
                     ("A4 롱 2.5% · 숏 1.5%", dict(move=0.025, move_short=0.015)), ("A5 = A1 + A2", "A5")):
        tr = []
        for D in days:
            if kw == "A2":
                sig = pb2_sig(D, long_ok=bool(D.ctx["sma50_up"]))
            elif kw == "A5":
                sig = pb2_sig(D, move=0.02, move_short=0.015, long_ok=bool(D.ctx["sma50_up"]))
            else:
                sig = pb2_sig(D, **kw)
            t = eng_trade(D, sig)
            if t:
                tr.append(t)
        L.append(line(name, tr, base)[0])
    out = RES / "reports" / "combo_lab.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\n완료 → {out}")


if __name__ == "__main__":
    main()
