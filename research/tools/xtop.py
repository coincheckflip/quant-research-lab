# -*- coding: utf-8 -*-
"""xtop.py — 트랙 E2 추가 '꼭대기 신호 청산' X-TOP·X-TOP2·X-TOP3·PEER (queue_m.md 그대로, 결과 보기 전 고정 2026-10-14). own_lab_s.py soxx|soxl 로 실행.
진입은 각 규칙 그대로: ② = 엔진 PB2(시장가·BAR2 손절), E2-4(가짜 이탈 회복 롱, 손절 신호봉 저가−0.2% (1~3%)), E2-6(추세 속 반 되돌림 롱·숏, 하루 최대 2회). 청산만 비교:
 ORIG = 규칙 원래 청산(② TP3_120 / E2-4·E2-6 TP3) · STOPEOD = 손절만 두고 15:55 · XTOP · XTOP2 · XTOP3. (my_calls.csv 는 가격·시각이 있는 매매가 3줄뿐이고 청산 기록이 없어 제외)
[더한 정의] a 의 '미실현 이익 ≥ +1.0%' 는 a 봉 종가 기준(방향 부호 적용). a 가 '진입 뒤 최고가'는 a 고가 ≥ 진입 뒤(진입 봉 포함, 시작 ≥ 진입 분) 5분봉 고가 최대. 숏은 아랫꼬리·양봉·저가 대칭.
 XTOP: a 봉 완성 뒤 다음 봉 b(음봉(숏은 양봉)·b 고가 ≤ a 고가(숏은 저가 ≥ a 저가)) 완성 → b 다음 분 시가 전량 청산. XTOP2: a 완성 → a 다음 분 시가 청산. XTOP3(롱만): XTOP 조건 + b 완성 시점에 주변 종목(NVDA·AMD·AVGO·MU·TSM; INTC·MRVL 데이터 없음) 당일 수익률(전일 정규장 종가 대비)이
   가장 약한 종목 ≤ −3% 이고 나머지 평균 ≤ +1.0% (숏 매매는 XTOP 그대로). 청산 전 손절·15:55 는 항상 유효. 비용 0.08%, 갭 없음(장중만).
 '놓친 상승' = 청산 뒤 15:55 까지 유리한 극값까지의 %(방향 기준) 평균, '지킨 이익' = 청산 뒤 15:55 까지 불리한 극값까지의 % 평균 (규칙이 발동한 매매만).
"""
import sys, json
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
tdir = Path(__file__).parent
src1 = open(tdir / "e2_lab.py").read(); src6 = open(tdir / "e2_six.py").read()
g = {"__file__": str(tdir / "e2_lab.py"), "__name__": "xt"}
sys.argv = ["x", sys.argv[1] if len(sys.argv) > 1 else "x"]
exec(compile(src1.split("# ── K, R")[0], "e2_lab_a", "exec"), g)                       # days, pb(② 매매), sim1 ...
seg2 = src1.split("def clip_dist")[1].split("res4 = {}")[0]
exec(compile("def clip_dist" + seg2, "e2_lab_b", "exec"), g)                           # scan_e24, sig4
seg3 = src6.split("rng = np.random.default_rng(5)")[1].split("cnt_day = {}")[0]
exec(compile("rng = np.random.default_rng(5)" + seg3, "e2_six_c", "exec"), g)          # mirror, scan6, sig_info
days, pb, sim1, per, LAST_FULL, COST = g["days"], g["pb"], g["sim1"], g["per"], g["LAST_FULL"], g["COST"]
sig4, sig_info, clip_d = g["sig4"], g["sig_info"], g["clip_d"]
MODE = sys.argv[1]

# ── 주변 종목 일중 수익률
peers = {}
for nm in ("NVDA", "AMD", "AVGO", "MU", "TSM"):
    df = pd.read_csv(ROOT / f"toss_data/soxl_lab/{nm}_1m.csv", usecols=["ts_utc", "close"], encoding="utf-8-sig")
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date; df["m"] = st.dt.hour * 60 + st.dt.minute - 570
    df = df[(df.m >= 0) & (df.m < 390)]
    dd = {}; pc = None
    for d, x in df.groupby("d"):
        if len(x) >= 300:
            dd[d] = (x.m.to_numpy(), x.close.to_numpy(), pc); pc = float(x.close.iloc[-1])
    peers[nm] = dd
def peer_state(d, m_end):
    rets = []
    for nm, dd in peers.items():
        if d not in dd or dd[d][2] is None: continue
        mm, cc, pc = dd[d]; k = np.searchsorted(mm, m_end, side="right") - 1
        if k >= 0: rets.append(cc[k] / pc - 1)
    if len(rets) < 4: return None
    rets = np.array(rets); i = int(np.argmin(rets)); others = np.delete(rets, i)
    return rets[i] <= -0.03 and others.mean() <= 0.01, rets[i], others.mean()

# ── 청산 시뮬 (1분봉, 5분봉 완성 시점에서 판정)
def sim_exit(D, j, s, e, stop, mode):
    n = len(D.m); b5 = D.b5; t0 = int(D.m[j]); a_idx = None; hmax = None; pending = None; fired = None
    for q in range(j, n):
        if pending is not None and q == pending:
            return s * (D.o[q] / e - 1) - COST, q, fired
        if D.m[q] >= 385: return s * (D.o[q] / e - 1) - COST, q, "EOD"
        if (D.l[q] <= stop) if s > 0 else (D.h[q] >= stop):
            px = stop if q == j else (min(D.o[q], stop) if s > 0 else max(D.o[q], stop))
            return s * (px / e - 1) - COST, q, "STOP"
        if mode in ("XTOP", "XTOP2", "XTOP3") and pending is None and (D.m[q] + 1) % 5 == 0:
            i = D.m[q] // 5
            if int(b5["m"][i]) < t0 or i + 1 >= len(b5["m"]): continue
            hs = b5["h"][:i + 1] if s > 0 else -b5["l"][:i + 1]
            first = [k for k in range(len(b5["m"])) if int(b5["m"][k]) >= t0][0]
            hmax_prev = (b5["h"][first:i] if s > 0 else -b5["l"][first:i]); hmax_prev = hmax_prev.max() if len(hmax_prev) else -1e18
            rg = b5["h"][i] - b5["l"][i]
            if a_idx is not None and i == a_idx + 1:                    # b 봉 판정 (XTOP·XTOP3)
                bar_bad = s * (b5["c"][i] - b5["o"][i]) < 0
                a_ext = b5["h"][a_idx] if s > 0 else b5["l"][a_idx]
                inside = (b5["h"][i] <= a_ext) if s > 0 else (b5["l"][i] >= a_ext)
                if bar_bad and inside and mode in ("XTOP", "XTOP3"):
                    if mode == "XTOP3" and s > 0:
                        ps = peer_state(D.d, int(b5["m"][i]) + 5)
                        if not (ps and ps[0]): a_idx = None; continue
                    pending = q + 1; fired = mode; continue
                a_idx = None
            if rg > 0 and a_idx is None:
                wick = (b5["h"][i] - max(b5["o"][i], b5["c"][i])) if s > 0 else (min(b5["o"][i], b5["c"][i]) - b5["l"][i])
                fav_hi = (b5["h"][i] if s > 0 else -b5["l"][i])
                vavg = b5["v"][max(0, i - 6):i].mean()
                if wick >= 0.45 * rg and b5["v"][i] >= 1.3 * vavg and fav_hi >= hmax_prev and s * (b5["c"][i] / e - 1) >= 0.01:
                    a_idx = i
                    if mode == "XTOP2": pending = q + 1; fired = "XTOP2"
    return s * (D.c[-1] / e - 1) - COST, n - 1, "END"
def after(D, q, px, s):
    hi, lo = D.h[q:].max(), D.l[q:].min()
    return (max(0, s * ((hi if s > 0 else lo) / px - 1)), max(0, s * (px / (lo if s > 0 else hi) - 1)))

# ── 진입 목록
ent = {"②": [], "E2-4": [], "E2-6": []}
for t in pb:
    if t["d"] <= LAST_FULL: ent["②"].append((t["D"], t["s"], t["j"], t["e"], t["e"] * (1 - t["s"] * t["sd"]), t["r"]))
for D, i, j, e, dist in sig4:
    if D.d <= LAST_FULL: ent["E2-4"].append((D, 1, j, e, e * (1 - dist), None))
cnt = {}; busy = {}
for D, sg, k, H, L, P in sorted(sig_info, key=lambda x: (x[0].d, x[2])):
    if D.d > LAST_FULL: continue
    b = D.b5; jk = int(np.searchsorted(D.m, int(b["m"][k]) + 5))
    if jk >= len(D.m) or cnt.get(D.d, 0) >= 2 or busy.get(D.d, -1) > jk: continue
    e = D.o[jk]; P_o = P if sg > 0 else -P
    stop_px = P_o * (1 - 0.002) if sg > 0 else P_o * (1 + 0.002); dist = clip_d(e, stop_px)
    tgt = (-H if sg < 0 else H)
    r3 = sim1(D, jk, sg, e * (1 - sg * dist), "TP3", e); busy[D.d] = r3[1]; cnt[D.d] = cnt.get(D.d, 0) + 1
    ent["E2-6"].append((D, sg, jk, e, e * (1 - sg * dist), r3[0]))
def stat(r):
    r = np.asarray(r, float)
    if not len(r): return "0회"
    return f"{len(r)}회 {np.mean(r>0):.0%} {r.mean()*100:+.2f}%"
def acct(r, lev):
    r = np.asarray(r, float); eq = np.cumprod(np.maximum(0, 1 + lev * r)); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
    return f"×{eq[-1]:.2f}/낙폭 {((eq/pk-1).min())*100:.0f}%"
out = {}
for rule, L in ent.items():
    print(f"=== {rule} ({len(L)}회, 롱 {sum(1 for x in L if x[1]>0)} 숏 {sum(1 for x in L if x[1]<0)})")
    res = {}
    for mode in ("ORIG", "STOPEOD", "XTOP", "XTOP2", "XTOP3"):
        rows = []
        for (D, s, j, e, stop, ro) in L:
            if mode == "ORIG":
                if ro is None: ro = sim1(D, j, s, stop, "TP3", e)[0]
                rows.append((D.d, s, ro, None, None, False)); continue
            m_ = "STOP" if mode == "STOPEOD" else mode
            r, q, why = sim_exit(D, j, s, e, stop, "NONE" if mode == "STOPEOD" else mode)
            fired = why in ("XTOP", "XTOP2", "XTOP3")
            mis, sav = after(D, min(q + 0, len(D.m) - 1), D.o[min(q, len(D.m) - 1)], s) if fired else (None, None)
            rows.append((D.d, s, r, mis, sav, fired))
        res[mode] = rows
        rr = [x[2] for x in rows]; fr = [x for x in rows if x[5]]
        cells = " | ".join(f"{p} {stat([x[2] for x in rows if per(x[0])==p])}" for p in ("앞", "뒤", "새"))
        extra = f" | 발동 {len(fr)}회 (놓친 상승 평균 {np.mean([x[3] for x in fr])*100:+.2f}% · 지킨 이익 평균 {np.mean([x[4] for x in fr])*100:+.2f}%)" if fr else ""
        print(f"  {mode}: {cells}{extra} | 2/3/4배 {acct(rr,2)} {acct(rr,3)} {acct(rr,4)}")
    out[rule] = {k: [(str(x[0]), x[1], x[2], x[5]) for x in v] for k, v in res.items()}
# PEER 참고표: ② 진입 뒤 보유 구간에서 한 번이라도 '약세 주변' 상태였던 매매 vs 아닌 매매 (ORIG 청산 결과)
rows = []
for (D, s, j, e, stop, ro) in ent["②"]:
    st_ = False
    for mm in range(int(D.m[j]) + 5, min(int(D.m[j]) + 125, 385), 5):
        ps = peer_state(D.d, mm)
        if ps and ps[0]: st_ = True; break
    rows.append((D.d, s, ro, st_))
yes = [r for r in rows if r[3]]; no = [r for r in rows if not r[3]]
print(f"=== PEER(② 진입 뒤 120분 안 '한 종목 ≤−3% & 나머지 평균 ≤+1%' 상태): 해당 {stat([r[2] for r in yes])} (앞 {stat([r[2] for r in yes if per(r[0])=='앞'])} | 뒤 {stat([r[2] for r in yes if per(r[0])=='뒤'])}) / 아님 {stat([r[2] for r in no])} (앞 {stat([r[2] for r in no if per(r[0])=='앞'])} | 뒤 {stat([r[2] for r in no if per(r[0])=='뒤'])})")
for sd, nm in ((1, "롱"), (-1, "숏")):
    a = [r[2] for r in rows if r[3] and r[1] == sd]; b = [r[2] for r in rows if not r[3] and r[1] == sd]
    print(f"    {nm}: 해당 {stat(a)} / 아님 {stat(b)}")
json.dump(out, open(ROOT / "research/s_out" / f"xtop_{MODE}.json", "w"))
