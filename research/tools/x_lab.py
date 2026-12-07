# -*- coding: utf-8 -*-
"""x_lab.py — 트랙 X ① BTC·ETH 5분봉 1% 단위 N-search 식 탐색 (트랙 C 할 일 1·2). 숫자는 결과 보기 전 고정(2026-10-13).
데이터: research/data_ext/crypto/{BTC,ETH}USDT_5m.csv.gz (바이낸스 선물 5분봉 2020-01~2026-10). 기간: 앞 2020-01-01~2023-06-30 / 뒤 2023-07-01~2026-09-22 / 새 2026-09-23~.
진입 = 매 정시(UTC) 5분봉 시가(신호는 그 전 완성 봉만). 청산: 익절 +1.0% 고정, 손절 {0.7, 1.0, 1.5}%, 최대 보유 {4, 12, 24}시간 → 9조합, 같은 봉에서 손절·익절 둘 다면 손절. 비용 왕복 0.08%(지정가 진입+시장가 청산)·0.12%(테이커 둘) 둘 다.
방향 규칙 11개 × (따라가기·반대) = 22: mom1h(|r1h|≥0.3%) · mom4h(≥0.6%) · mom24h(≥1.5%) · vwap(UTC 당일 VWAP 대비 ±0.3%) · pdhl(전일 고가 위=롱·전일 저가 아래=숏) · rpos(최근 24h 범위 위치 >0.8 롱·<0.2 숏) ·
  asia(UTC 00~08 범위 돌파: 08시 이후 같은 날 종가가 범위 위/아래) · usopen(14:00 UTC 정시 진입만: 13:30~14:00 수익률 부호) · rsi2(시간봉 RSI(2) <10 롱 / >90 숏) · vsurge(직전 1시간 거래량 ≥ 24h 평균×2, 그 봉 방향) · lead(BTC 는 ETH, ETH 는 BTC 의 직전 1시간 ±0.3%).
필터 10: 없음 · 변동성 높음/낮음(직전 24h 범위 ≥/≤ 직전 20일 평균) · 상승/하락 추세(종가 ≷ 직전 20일 일종가 평균) · 평일/주말 · 시간대 3개(UTC 0~8, 8~16, 16~24).
판정: 앞·뒤 각 200회 이상 · 앞·뒤 모두 매매당 평균 > 0 → 후보. 무작위 기준선: 같은 탐색에서 방향을 동전으로 한 것 5회(최고 min(앞,뒤) 비교). C0: 매 정시 동전 방향. 워크포워드 대표는 이번엔 안 함(표 아래 '확인 못 한 것').
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
TP = 0.01; SLS = (0.007, 0.010, 0.015); HOLDS = (48, 144, 288); COSTS = (0.0008, 0.0012)
T_A, T_B, T_N = pd.Timestamp("2023-07-01", tz="UTC"), pd.Timestamp("2026-09-23", tz="UTC"), None
def load(n):
    df = pd.read_csv(ROOT / f"research/data_ext/crypto/{n}USDT_5m.csv.gz")
    df["t"] = pd.to_datetime(df.open_time_utc_ms, unit="ms", utc=True); return df
D = {n: load(n) for n in ("BTC", "ETH")}
rng = np.random.default_rng(17)

def outcomes(df, E):
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close")); W = 288
    idx = E[:, None] + np.arange(W)[None, :]
    H_, L_ = h[idx], l[idx]; eo = o[E][:, None]
    res = {}
    for s in (1, -1):
        up = (H_ >= eo * (1 + TP)) if s > 0 else (L_ <= eo * (1 - TP))
        t_tp = np.where(up.any(1), up.argmax(1), W + 1)
        for sl in SLS:
            dn = (L_ <= eo * (1 - sl)) if s > 0 else (H_ >= eo * (1 + sl))
            t_sl = np.where(dn.any(1), dn.argmax(1), W + 1)
            for hold in HOLDS:
                end_px = c[E + hold - 1]
                r = np.where(np.minimum(t_tp, t_sl) < hold, np.where(t_sl <= t_tp, -sl, TP), s * (end_px / o[E] - 1))
                res[(s, sl, hold)] = r
    return res

def features(name):
    df = D[name]; oth = D["ETH" if name == "BTC" else "BTC"]
    c = df.close.to_numpy(float); h = df.high.to_numpy(float); l = df.low.to_numpy(float); v = df.volume.to_numpy(float); t = df.t
    n = len(df); E = np.flatnonzero((df.open_time_utc_ms.to_numpy() % 3600000 == 0))
    E = E[(E > 288 * 21) & (E < n - 289)]
    def ret(k): return c[E - 1] / c[E - 1 - k] - 1
    F = {"r1": ret(12), "r4": ret(48), "r24": ret(288)}
    hour = t.dt.hour.to_numpy()[E]; dow = t.dt.dayofweek.to_numpy()[E]; day = t.dt.floor("D")
    # 당일 VWAP (UTC) — 진입 전까지
    tp_ = (h + l + c) / 3; dv = pd.Series(tp_ * v).groupby(day.to_numpy()).cumsum().to_numpy(); vv = pd.Series(v).groupby(day.to_numpy()).cumsum().to_numpy()
    vw = dv / np.maximum(vv, 1e-9); F["vwdev"] = c[E - 1] / vw[E - 1] - 1
    # 전일 고저
    dd = pd.DataFrame({"d": day, "h": h, "l": l}).groupby("d").agg(H=("h", "max"), L=("l", "min")); dd["pH"] = dd.H.shift(1); dd["pL"] = dd.L.shift(1)
    F["pH"] = day.map(dd.pH).to_numpy()[E]; F["pL"] = day.map(dd.pL).to_numpy()[E]; F["c1"] = c[E - 1]
    # 24h 범위 위치
    rh = pd.Series(h).rolling(288).max().to_numpy(); rl = pd.Series(l).rolling(288).min().to_numpy()
    F["rpos"] = (c[E - 1] - rl[E - 1]) / np.maximum(rh[E - 1] - rl[E - 1], 1e-9); F["rng24"] = (rh[E - 1] - rl[E - 1]) / c[E - 1]
    # 아시아 범위 (같은 UTC 날 00~08)
    ah = np.full(n, np.nan); al = np.full(n, np.nan)
    tmp = pd.DataFrame({"d": day, "hr": t.dt.hour, "h": h, "l": l}); a = tmp[tmp.hr < 8].groupby("d").agg(H=("h", "max"), L=("l", "min"))
    F["aH"] = day.map(a.H).to_numpy()[E]; F["aL"] = day.map(a.L).to_numpy()[E]
    # usopen: 13:30~14:00 수익률 (진입 14:00 만)
    F["us"] = np.where(hour == 14, c[E - 1] / c[E - 7] - 1, np.nan)
    # rsi2 시간봉
    hc = pd.Series(c).iloc[::12]; hd = hc.diff(); up = hd.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-hd.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    rsi = (100 - 100 / (1 + up / dn.replace(0, np.nan))).reindex(range(n)).ffill().to_numpy(); F["rsi"] = rsi[E - 1]
    # vsurge
    v1 = pd.Series(v).rolling(12).sum().to_numpy(); v24 = pd.Series(v).rolling(288).mean().to_numpy() * 12
    F["vs"] = v1[E - 1] / np.maximum(v24[E - 1], 1e-9); F["lastdir"] = np.sign(F["r1"])
    # lead
    oc = oth.close.to_numpy(float); F["lead"] = oc[E - 1] / oc[E - 13] - 1
    # 필터
    avg20 = pd.Series(F["rng24"]).rolling(24 * 20, min_periods=100).mean().to_numpy()
    ma20 = pd.Series(c).rolling(288 * 20).mean().to_numpy()[E - 1]
    FL = {"없음": np.ones(len(E), bool), "변동성높음": F["rng24"] >= avg20, "변동성낮음": F["rng24"] <= avg20, "상승추세": c[E - 1] > ma20, "하락추세": c[E - 1] < ma20,
          "평일": dow < 5, "주말": dow >= 5, "UTC0~8": hour < 8, "UTC8~16": (hour >= 8) & (hour < 16), "UTC16~24": hour >= 16}
    # 방향
    S = {}
    sg = lambda x, th: np.where(x >= th, 1, np.where(x <= -th, -1, 0))
    S["mom1h"] = sg(F["r1"], .003); S["mom4h"] = sg(F["r4"], .006); S["mom24h"] = sg(F["r24"], .015); S["vwap"] = sg(F["vwdev"], .003)
    S["pdhl"] = np.where(F["c1"] > F["pH"], 1, np.where(F["c1"] < F["pL"], -1, 0))
    S["rpos"] = np.where(F["rpos"] > .8, 1, np.where(F["rpos"] < .2, -1, 0))
    S["asia"] = np.where((hour >= 8) & (F["c1"] > F["aH"]), 1, np.where((hour >= 8) & (F["c1"] < F["aL"]), -1, 0))
    S["usopen"] = np.where(np.isfinite(F["us"]), sg(np.nan_to_num(F["us"]), 1e-9), 0)
    S["rsi2"] = np.where(F["rsi"] < 10, 1, np.where(F["rsi"] > 90, -1, 0))
    S["vsurge"] = np.where(F["vs"] >= 2, F["lastdir"], 0).astype(int); S["lead"] = sg(F["lead"], .003)
    return df, E, S, FL

def period(df, E):
    t = df.t.to_numpy()[E]; tt = pd.to_datetime(t, utc=True)
    return np.where(tt < T_A, 0, np.where(tt < T_B, 1, 2))

out = {}
for name in ("BTC", "ETH"):
    df, E, S, FL = features(name); res = outcomes(df, E); P = period(df, E)
    ndays = len(E) / 24
    # 롱/숏 결과 인덱싱
    def trade_r(d, ex, cost):
        s, sl, hold = ex
        r = np.where(d > 0, res[(1, sl, hold)], res[(-1, sl, hold)]) - cost
        return r
    EX = [(sl, hold) for sl in SLS for hold in HOLDS]
    rows = []
    # C0 동전
    for cost in COSTS:
        for (sl, hold) in EX:
            d = rng.integers(0, 2, len(E)) * 2 - 1
            r = trade_r(d, (0, sl, hold), cost)
            out[(name, "C0", cost, sl, hold)] = (r[P == 0].mean(), r[P == 1].mean(), len(r))
    def evaluate(Sx, tag):
        best = []
        cnt_both = 0; tot = 0
        for rn, sv in Sx.items():
            for mode, sgn in (("따라", 1), ("반대", -1)):
                d0 = sv * sgn
                for fn, fm in FL.items():
                    d = np.where(fm, d0, 0)
                    if (d != 0).sum() < 400: continue
                    for cost in COSTS:
                        for (sl, hold) in EX:
                            r = trade_r(np.where(d == 0, 1, d), (0, sl, hold), cost)
                            ma = (d != 0) & (P == 0); mb = (d != 0) & (P == 1)
                            na, nb = ma.sum(), mb.sum()
                            if na < 200 or nb < 200: continue
                            a, b = r[ma].mean(), r[mb].mean(); tot += 1
                            if a > 0 and b > 0: cnt_both += 1
                            best.append((min(a, b), a, b, na, nb, rn, mode, fn, cost, sl, hold, (d != 0).sum() / ndays, r[(d != 0) & (P == 2)].mean() if ((d != 0) & (P == 2)).sum() else np.nan, ((d != 0) & (P == 2)).sum()))
        best.sort(key=lambda x: -x[0])
        return best, cnt_both, tot
    best, cb, tot = evaluate(S, "real")
    # 무작위 방향 5회: 각 규칙의 신호 날은 같되 방향만 동전
    nulls = []
    for k in range(5):
        Sn = {rn: np.where(sv != 0, rng.integers(0, 2, len(E)) * 2 - 1, 0) for rn, sv in S.items()}
        bn, cbn, totn = evaluate(Sn, "null"); nulls.append((bn[0][0] if bn else np.nan, cbn, totn))
    out[(name, "search")] = dict(best=best[:15], cb=cb, tot=tot, nulls=nulls, n=len(E))
    print(f"=== {name}: 진입 {len(E)}개(정시) / {ndays:.0f}일")
    for cost in COSTS:
        print(f"  C0 동전 방향 (비용 {cost*100:.2f}%) 앞/뒤 평균: " + " ".join(f"SL{sl*100:.1f}/{hold//12}h {out[(name,'C0',cost,sl,hold)][0]*100:+.2f}/{out[(name,'C0',cost,sl,hold)][1]*100:+.2f}" for (sl, hold) in EX[:9:2]))
    print(f"  탐색 조합 {tot}개(앞·뒤 각 200회+) 중 앞·뒤 모두>0 {cb}개 ({cb/max(tot,1):.1%})")
    print(f"  무작위 방향 5회: 최고 min(앞,뒤) {[f'{x[0]*100:+.2f}%' for x in nulls]} 둘다>0 비율 {[f'{x[1]/max(x[2],1):.1%}' for x in nulls]}")
    print("  실제 상위 12 (min(앞,뒤) 순, ★판정 아님 — 고른 뒤 값): 규칙·방향·필터 | 비용 SL/보유 | 앞(n) 뒤(n) | 하루 신호 | 새 평균(n)")
    for b in best[:12]:
        print(f"   {b[5]}·{b[6]}·{b[7]} | {b[8]*100:.2f}% SL{b[9]*100:.1f}% {b[10]//12}h | 앞 {b[1]*100:+.2f}%({b[3]}) 뒤 {b[2]*100:+.2f}%({b[4]}) | 하루 {b[11]:.2f} | 새 {b[12]*100:+.2f}%({b[13]})")
    # 규칙별 평균 (비용 0.08%, SL1.0 hold 12h, 필터 없음)
    print("  규칙별(필터 없음, SL1.0%/12h, 비용 0.08%) 앞/뒤 평균 (n):")
    ex = (1, 0.010, 144)
    for rn, sv in S.items():
        for mode, sgn in (("따라", 1), ("반대", -1)):
            d = sv * sgn; r = np.where(sv != 0, np.where(d > 0, res[(1, .010, 144)], res[(-1, .010, 144)]) - 0.0008, np.nan)
            ma = (sv != 0) & (P == 0); mb = (sv != 0) & (P == 1)
            if ma.sum() > 50 and mb.sum() > 50: print(f"    {rn}·{mode}: 앞 {np.nanmean(r[ma])*100:+.2f}% ({ma.sum()}) 뒤 {np.nanmean(r[mb])*100:+.2f}% ({mb.sum()})")
json.dump({f"{k[0]}": {"best": [list(map(float, b[:5])) + list(b[5:8]) + [float(x) for x in b[8:]] for b in v["best"]], "cb": v["cb"], "tot": v["tot"]} for k, v in out.items() if k[1] == "search"}, open(ROOT / "research/s_out/x_lab.json", "w"), default=str)
