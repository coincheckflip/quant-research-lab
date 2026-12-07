# -*- coding: utf-8 -*-
"""xl_lab.py — 트랙 XL: BTC·ETH '증거금 2% · 50배' 운용 XL1~XL4. 숫자는 결과 보기 전 고정(2026-10-14, queue_add_20261014.md 그대로).
진입 규칙·데이터·기간·4개 변형은 x_lab.py(batch_x001)와 같음: 매 정시(UTC) 5분봉 시가 진입, 방향 규칙 11종(필터 없음). 새 진입 규칙 없음.
각 (규칙, 코인)마다 '따라/반대' 중 앞 기간(2020-01~2023-06) XL1 하루 평균 계좌 %가 나은 쪽 1개만 고정 → XL1~XL4 모두 같은 방향.
모든 수익은 '계좌 %' (명목 가격 수익 × 노출). XL1~2 는 증거금 2% × 50배 = 명목 계좌 100%, XL4 는 명목 계좌 100%(1배).
 XL1: 익절 +1.0%(명목), 손절 없음 = 청산가 −1.5%(유지증거금률 0.5%). 청산 시 계좌 −2.0%(증거금 전액) −0.04%(진입 수수료) −0.06%(청산 수수료) = −2.10%.
      익절·시간 청산 시 비용 왕복 0.08%. 최대 보유 24h(288봉) 뒤 시장가 청산. 같은 5분봉에 익절·청산 둘 다면 청산.
 XL2: XL1 + 손절 −0.7%(명목) → 계좌 −0.7% −0.08%. 같은 봉에 둘 다면 손절.
 XL3: XL1 인데 BTC·ETH·규칙 전체 신호를 시간순으로 동시 최대 5개까지(같은 시각이면 BTC 먼저, 규칙 순서대로). 각 포지션 증거금 2%.
 XL4: 비교 — 같은 진입, 계좌 1배(증거금 100%), 손절 −1.5%·익절 +1.0%, 청산 수수료 없음, 왕복 0.08%.
 펀딩: 보유 중 UTC 00·08·16 시각이 지나면 한 번에 명목의 0.01% 지불(롱·숏 모두 지불, 보수적). 진입 봉 시작과 같은 시각은 안 셈.
 XL1·XL2·XL4 는 규칙별로 한 번에 한 포지션(보유 중 신호 건너뜀).
기간: 앞 2020-01-01~2023-06-30 / 뒤 2023-07-01~2026-09-22 / 새 2026-09-23~. 판정: 앞·뒤 둘 다 하루 평균 계좌 % > 0 이고 무작위 방향 95선 위(무작위도 같은 방식으로 앞에서 나은 쪽을 골라 같은 구간 평가) → 후보.
무작위 기준선: 각 (규칙,코인)의 신호 시각은 그대로, 방향만 동전 20회. 5,000만 도달: 시작 2,200만·2026-10-14~2027-02-26(주말 포함 135일), 복원추출, 푸아송 횟수, 10,000회.
기본 점검: 진입 시각(UTC 시)별 평균 표(미래 정보 버그 확인용).
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
_src = open(ROOT / "research/tools/x_lab.py", encoding="utf-8").read().split("out = {}")[0]
exec(_src, globals())          # D, features(), period(), T_A, T_B 재사용 (x_lab 의 규칙 그대로)

W = 288; TP = 0.01; LIQ = 0.015; STOP = 0.007; COST = 0.0008; FUND = 0.0001
LIQ_LOSS = 0.0210
rng2 = np.random.default_rng(2026)


def exits(df, E):
    """각 진입 E(봉 인덱스)·방향 s 에 대해 XL1/XL2/XL4 의 (청산 봉 인덱스, 계좌 수익, 유형) — 펀딩 전."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    ot = df.open_time_utc_ms.to_numpy()
    fb = ((ot % (8 * 3600000)) == 0).astype(int); cum = np.cumsum(fb)
    idx = E[:, None] + np.arange(W)[None, :]
    H_, L_ = h[idx], l[idx]; eo = o[E][:, None]
    last = c[E + W - 1]
    res = {}
    for s in (1, -1):
        up = (H_ >= eo * (1 + TP)) if s > 0 else (L_ <= eo * (1 - TP))
        t_tp = np.where(up.any(1), up.argmax(1), 10**6)
        tm = s * (last / o[E] - 1)
        for tag, lvl in (("L", LIQ), ("S", STOP), ("4", LIQ)):
            dn = (L_ <= eo * (1 - lvl)) if s > 0 else (H_ >= eo * (1 + lvl))
            t_lo = np.where(dn.any(1), dn.argmax(1), 10**6)
            lose = (t_lo < 10**6) & (t_lo <= t_tp)    # 같은 봉이면 손실 쪽
            texit = np.where(lose, t_lo, np.where(t_tp < 10**6, t_tp, W - 1))
            kind = np.where(lose & (t_lo < 10**6), "L", np.where(t_tp < 10**6, "T", "E"))
            kind = np.where(lose & (t_lo < 10**6), "L", kind)
            if tag == "L":
                r = np.where(kind == "L", -LIQ_LOSS, np.where(kind == "T", TP - COST, tm - COST))
            elif tag == "S":
                r = np.where(kind == "L", -STOP - COST, np.where(kind == "T", TP - COST, tm - COST))
            else:
                r = np.where(kind == "L", -LIQ - COST, np.where(kind == "T", TP - COST, tm - COST))
            xb = E + texit
            nf = cum[xb] - cum[E]
            r = r - nf * FUND * np.where(kind == "L", 0, 1)
            res[(tag, s)] = (xb, r, kind)
    return res


def chain(E, xb, r, d, mask):
    """규칙 하나: 신호 d≠0 인 진입 중 이전 포지션 청산 뒤에만 진입. 반환 선택 인덱스."""
    sel = []; busy = -1
    for i in np.flatnonzero(mask):
        if E[i] > busy:
            sel.append(i); busy = xb[i, 0] if False else busy
            busy = xb[i]
    return np.array(sel, int)


def run_rule(E, ex, d, tag, mask):
    xb = np.where(d > 0, ex[(tag, 1)][0], ex[(tag, -1)][0]); r = np.where(d > 0, ex[(tag, 1)][1], ex[(tag, -1)][1]); k = np.where(d > 0, ex[(tag, 1)][2], ex[(tag, -1)][2])
    sel = []; busy = -1
    for i in np.flatnonzero(mask):
        if E[i] > busy:
            sel.append(i); busy = xb[i]
    sel = np.array(sel, int)
    return sel, r[sel], k[sel], xb[sel]


def stats(P, sel, r, k, days):
    out = {}
    for nm, p in (("앞", 0), ("뒤", 1), ("새", 2)):
        m = P[sel] == p; n = int(m.sum()); rr = r[m]
        out[nm] = dict(n=n, win=float((rr > 0).mean()) if n else np.nan, mean=float(rr.mean()) if n else np.nan,
                       day=float(rr.sum() / days[p]) if days[p] else np.nan, liq=float((k[m] == "L").mean()) if n else np.nan, perday=n / days[p] if days[p] else np.nan)
    return out


def maxrun(flags):
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0; best = max(best, cur)
    return best


def equity_dd(r_ordered, flags=None):
    eq = np.cumprod(1 + np.asarray(r_ordered)); pk = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    return float(eq[-1]), float((eq / pk - 1).min())


def mc(r, rate, days=135, L=1.0, n=10000, seed=5):
    g = np.random.default_rng(seed); r = np.asarray(r)
    cnt = g.poisson(rate * days, n); mx = int(cnt.max())
    x = g.choice(r, (n, mx)); f = np.maximum(0, 1 + x); f[np.arange(mx)[None, :] >= cnt[:, None]] = 1.0
    path = 2200 * np.cumprod(f, axis=1); fin = path[:, -1]; low = np.minimum(path.min(1), 2200)
    return float((fin >= 5000).mean()), float((low <= 1100).mean()), float(np.median(fin))


RULES = ["mom1h", "mom4h", "mom24h", "vwap", "pdhl", "rpos", "asia", "usopen", "rsi2", "vsurge", "lead"]
store = {}
rows = []; hour_tab = {}; sel_dir = {}
res_all = {}
for name in ("BTC", "ETH"):
    df, E, S, FL = features(name)
    ex = exits(df, E); P = period(df, E)
    t_ms = df.open_time_utc_ms.to_numpy()[E]
    days = [ (pd.Timestamp("2023-06-30", tz="UTC") - pd.Timestamp(t_ms[0], unit="ms", tz="UTC")).days + 1,
             (pd.Timestamp("2026-09-22", tz="UTC") - pd.Timestamp("2023-07-01", tz="UTC")).days + 1,
             (pd.Timestamp(t_ms[-1], unit="ms", tz="UTC") - pd.Timestamp("2026-09-23", tz="UTC")).days + 1 ]
    hrs = ((t_ms // 3600000) % 24).astype(int)
    for rn in RULES:
        sv = S[rn]; mask = sv != 0
        if mask.sum() < 400: continue
        best = None
        for mode, sg_ in (("따라", 1), ("반대", -1)):
            d = np.where(mask, sv * sg_, 1)
            sel, r, k, xb = run_rule(E, ex, d, "L", mask)
            st = stats(P, sel, r, k, days)
            if best is None or st["앞"]["day"] > best[0]["앞"]["day"]: best = (st, mode, sg_)
        st1, mode, sg_ = best; d = np.where(mask, sv * sg_, 1)
        out = {"XL1": st1}
        selx, rx, kx, _x = run_rule(E, ex, d, "L", mask)
        out["XL1"]["run"] = maxrun(kx == "L")
        out["XL1"]["eq_back"] = equity_dd(rx[P[selx] == 1])
        sel2, r2, k2, xb2 = run_rule(E, ex, d, "S", mask); out["XL2"] = stats(P, sel2, r2, k2, days)
        sel4, r4, k4, xb4 = run_rule(E, ex, d, "4", mask); out["XL4"] = stats(P, sel4, r4, k4, days)
        # 시각별 점검(XL4)
        for h_ in range(24):
            mm = hrs[sel4] == h_
            hour_tab.setdefault(h_, []).extend(r4[mm].tolist())
        # 무작위 방향 20회 (같은 신호 시각, 방향만 동전; 앞에서 나은 쪽 선택)
        nul = []
        for _ in range(20):
            dn = np.where(mask, rng2.integers(0, 2, len(E)) * 2 - 1, 1)
            bst = None
            for sg2 in (1, -1):
                dd = np.where(mask, dn * sg2, 1); s_, r_, k_, x_ = run_rule(E, ex, dd, "L", mask); st = stats(P, s_, r_, k_, days)
                if bst is None or st["앞"]["day"] > bst["앞"]["day"]: bst = st
            nul.append((bst["앞"]["day"], bst["뒤"]["day"]))
        rows.append(dict(coin=name, rule=rn, mode=mode, out=out, nul=nul))
        res_all[(name, rn)] = dict(E=E, ex=ex, d=d, mask=mask, P=P, t_ms=t_ms, days=days, hrs=hrs, df=df)
    print(f"[{name}] 진입 {len(E)}개 / 기간 일수 앞 {days[0]} 뒤 {days[1]} 새 {days[2]}", flush=True)

# ---------------- 출력 ----------------
fmt = lambda x: f"{x*100:+.3f}%"
for xl in ("XL1", "XL2", "XL4"):
    print(f"\n=== {xl}  (규칙·방향 | 앞 n/승/매매당/하루 | 뒤 n/승/매매당/하루 | 새 n/하루 | 청산% 앞/뒤 | 무작위 95선(하루) 앞/뒤) ===")
    nul_front = np.array([x[0] for r_ in rows for x in r_["nul"]]); nul_back = np.array([x[1] for r_ in rows for x in r_["nul"]])
    n95a, n95b = np.percentile(nul_front, 95), np.percentile(nul_back, 95)
    for r_ in rows:
        o = r_["out"][xl]
        print(f" {r_['coin']} {r_['rule']}·{r_['mode']} | 앞 {o['앞']['n']}/{o['앞']['win']:.0%}/{fmt(o['앞']['mean'])}/{fmt(o['앞']['day'])} | 뒤 {o['뒤']['n']}/{o['뒤']['win']:.0%}/{fmt(o['뒤']['mean'])}/{fmt(o['뒤']['day'])} | 새 {o['새']['n']}/{fmt(o['새']['day']) if o['새']['n'] else '-'} | 청산 {o['앞']['liq']:.0%}/{o['뒤']['liq']:.0%} | 하루 {o['앞']['perday']:.2f}회" + (f" | 연속청산 최대 {o['run']}회, 뒤 복리 ×{o['eq_back'][0]:.3f} 낙폭 {o['eq_back'][1]*100:.0f}%" if 'run' in o else ""))
    print(f"  무작위(앞에서 나은 쪽 선택) 하루 평균 95선: 앞 {fmt(n95a)} 뒤 {fmt(n95b)}")
    pas = [r_ for r_ in rows if r_["out"][xl]["앞"]["day"] > 0 and r_["out"][xl]["뒤"]["day"] > 0]
    print(f"  앞·뒤 하루평균 둘 다 > 0: {len(pas)}/{len(rows)}  " + ", ".join(f"{r_['coin']}·{r_['rule']}" for r_ in pas))
    # 기준선 위
    both = [r_ for r_ in pas if r_["out"][xl]["앞"]["day"] > n95a and r_["out"][xl]["뒤"]["day"] > n95b]
    print(f"  + 무작위 95선 위: {len(both)}  " + ", ".join(f"{r_['coin']}·{r_['rule']}" for r_ in both))

print("\n=== 진입 시각(UTC 시)별 평균 계좌 % (XL4 매매 전체, 점검용) ===")
print(" ".join(f"{h_:02d}h:{np.mean(v)*100:+.2f}%({len(v)})" for h_, v in sorted(hour_tab.items())))

# ---------------- XL3 ----------------
print("\n=== XL3: 22개 신호 줄을 합쳐 동시 최대 5개 (XL1 청산) ===")
ev = []
for oi, (name, rn) in enumerate([(c_, r_) for c_ in ("BTC", "ETH") for r_ in RULES]):
    if (name, rn) not in res_all: continue
    z = res_all[(name, rn)]; E_, ex_, d_, mask_ = z["E"], z["ex"], z["d"], z["mask"]
    xb = np.where(d_ > 0, ex_[("L", 1)][0], ex_[("L", -1)][0]); r = np.where(d_ > 0, ex_[("L", 1)][1], ex_[("L", -1)][1]); k = np.where(d_ > 0, ex_[("L", 1)][2], ex_[("L", -1)][2])
    ot = z["df"].open_time_utc_ms.to_numpy(); ct = ot + 300000
    for i in np.flatnonzero(mask_):
        ev.append((int(ot[E_[i]]), oi, int(ct[xb[i]]), float(r[i]), str(k[i]), int(z["P"][i])))
ev.sort()
active = []; take = []
for t0, oi, t1, r, k, p in ev:
    active = [x for x in active if x > t0]
    if len(active) < 5:
        active.append(t1); take.append((t0, t1, r, k, p))
take.sort(key=lambda x: x[1])         # 청산 시각 순
arr_r = np.array([x[2] for x in take]); arr_k = np.array([x[3] for x in take]); arr_p = np.array([x[4] for x in take]); arr_t1 = np.array([x[1] for x in take])
dayP = res_all[("BTC", "mom1h")]["days"]
xl3 = {}
for nm, p in (("앞", 0), ("뒤", 1), ("새", 2)):
    m = arr_p == p; rr = arr_r[m]
    xl3[nm] = dict(n=int(m.sum()), win=float((rr > 0).mean()), mean=float(rr.mean()), day=float(rr.sum() / dayP[p]), perday=m.sum() / dayP[p], liq=float((arr_k[m] == "L").mean()))
    print(f" {nm}: {m.sum()}회 승률 {(rr>0).mean():.0%} 매매당 {fmt(rr.mean())} 하루 평균 {fmt(rr.sum()/dayP[p])} (하루 {m.sum()/dayP[p]:.1f}회) 청산 {(arr_k[m]=='L').mean():.0%}")
for nm, p in (("앞", 0), ("뒤", 1)):
    m = arr_p == p
    lq = (arr_k[m] == "L")
    eqf, dd = equity_dd(arr_r[m])
    # 하루 합산 계좌 변동 (청산 시각 기준 UTC 일)
    dts = pd.to_datetime(arr_t1[m], unit="ms", utc=True).floor("D")
    day_sum = pd.Series(arr_r[m]).groupby(dts.to_numpy()).sum()
    print(f"  {nm}: 연속 청산 최대 {maxrun(lq)}회, 복리 ×{eqf:.2f} 낙폭 {dd*100:.0f}%, 하루 최악 {day_sum.min()*100:+.2f}% 하루 최고 {day_sum.max()*100:+.2f}%, 양수 날 {(day_sum>0).mean():.0%}")
    # 연속 청산 구간 낙폭
    best = (0, 0.0); cur = 0; acc = 0.0
    for f_, rv in zip(lq, arr_r[m]):
        if f_: cur += 1; acc += rv
        else: cur = 0; acc = 0.0
        if cur > best[0] or (cur == best[0] and acc < best[1]): best = (cur, acc)
    print(f"  {nm}: 최장 연속 청산 {best[0]}회 누적 계좌 {best[1]*100:+.1f}%")

# ---------------- 5,000만 도달 ----------------
print("\n=== 5,000만 원 도달 (시작 2,200만, 2026-10-14~2027-02-26 주말 포함 135일, 10,000회, 증거금 2%·50배 고정) ===")
tot_days = sum(dayP)
pool = arr_r
rate = len(pool) / tot_days
for lab, rr in (("XL3 실제", pool), ("XL3 ZERO(평균 0)", pool - pool.mean())):
    for k_ in (1, 2):
        h_, b_, med = mc(rr, rate * k_)
        print(f" {lab} ×{k_}횟수({rate*k_:.1f}/일): 도달 {h_:.1%} / −50%이하 {b_:.1%} / 자산 중앙값 {med:,.0f}만")
for xl in ("XL1", "XL2", "XL4"):
    allr = []; dd_ = 0
    for r_ in rows:
        o = r_["out"][xl]
    # 규칙 풀: 모든 (규칙,코인) 매매
res_pool = {}
for xl, tag in (("XL1", "L"), ("XL2", "S"), ("XL4", "4")):
    allr = []; npd = 0
    for key, z in res_all.items():
        E_, ex_, d_, mask_, P_ = z["E"], z["ex"], z["d"], z["mask"], z["P"]
        s_, r_, k_, x_ = run_rule(E_, ex_, d_, tag, mask_)
        allr.extend(r_.tolist()); npd += len(r_)
    allr = np.array(allr); rate = len(allr) / tot_days
    h_, b_, med = mc(allr, rate)
    h0, b0, m0 = mc(allr - allr.mean(), rate)
    print(f" {xl} 22개 줄 합치기(겹침 무시): 매매 {len(allr)}회 평균 {fmt(allr.mean())} 하루 {rate:.1f}회 → 도달 {h_:.1%} / −50%이하 {b_:.1%} (ZERO {h0:.1%}/{b0:.1%})")
json.dump({"rows": [{"coin": r_["coin"], "rule": r_["rule"], "mode": r_["mode"], "out": r_["out"]} for r_ in rows], "xl3": xl3}, open(ROOT / "research/s_out/xl_lab.json", "w"), default=float)
