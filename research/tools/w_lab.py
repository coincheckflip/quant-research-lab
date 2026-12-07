# -*- coding: utf-8 -*-
"""w_lab.py — 트랙 W: W1 국면 필터(일·주·월 '한 방향') · W2 VAL 회복→VAH · W3 가치 안 개장 첫 1시간 쉼. 숫자·정의 = queue_m.md '트랙 W' 절 그대로 (결과 보기 전 고정, 2026-10-13).
SOXX 본주 실제 일봉(daily_long/SOXX.csv)·1분봉(toss_data SOXX_1m.csv) 사용 — 가격 수준 비교(가치 구역)는 합성이 아니라 실제 SOXX 좌표에서 함. 매매 결과는 SOXX 수익 ×3 − 0.08% (W2) / ② 매매 목록(e2a_{soxl,soxx}.json: 엔진 PB2 TP3_120)의 SOXL·SOXX×3 결과 (W1·W3).
[정의] 한 방향 상승(봉) = 고점↑·저점↑·종가 > 직전 봉 고점, 한 방향 하락 = 고점↓·저점↓·종가 < 직전 봉 저점, 그 밖 = 박스. 일·주·월 모두 '그날 전 완성 봉'(그날 이전 마지막 완성된 일/주/월봉과 그 직전 봉 비교). 주 = ISO 주, 월 = 달력 월.
 가치 구역(전 거래일 정규장 SOXX 1분봉 거래량): 가격 구간(전일 종가의 0.1%)별 거래량(1분 (고+저+종)/3 위치) → POC = 최대 구간, 70% 가치 구역 = POC 에서 위·아래 2구간 합이 큰 쪽으로 70% 찰 때까지 확장(표준 TPO 방식) → VAH·VAL.
 W1 정책(결과 보기 전 3개, 계열 3번): a = ② 일봉 한 방향 하락이면 롱 쉼 · b = ② 일봉 한 방향 상승이면 숏 쉼(대칭) · c = ② 주봉 한 방향 하락이면 롱 쉼.
 W2: 5분봉 종가가 VAL 아래 → 이후 처음 종가가 VAL 위 → 다음 봉 시가 롱, 목표 VAH(진입가가 VAH 아래일 때만), 손절 = 그날 지금까지 저점 −0.1%, 15:55 청산. 대칭 숏(VAH 위 → VAH 아래, 목표 VAL, 손절 고점 +0.1%). 하루 1회. 'W1 박스 국면(일봉 전날 박스)일 때만' 판 같이.
 W3: 시가가 전 거래일 VAL~VAH 안이면 그날 09:30~10:30 ET 시작 ② 신호 쉼(진입 봉 시작 < 10:30).
"""
import sys, json
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research" / "tools"))
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
def per(d): return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")
def stat(r):
    r = np.asarray(r, float)
    if not len(r): return "0회"
    return f"{len(r)}회 {np.mean(r>0):.0%} {r.mean()*100:+.2f}%"
def prow(tr):
    return " | ".join(f"{p} {stat([t[2] for t in tr if per(t[0])==p])}" for p in ("앞", "뒤", "새"))

# ── SOXX 일봉 상태
dl = pd.read_csv(ROOT / "research/data_ext/daily_long/SOXX.csv", parse_dates=["Date"]).set_index("Date")
dl = dl[dl.index <= "2026-10-12"]
def state(df):
    h, l, c = df.High.to_numpy(), df.Low.to_numpy(), df.Close.to_numpy(); out = np.array(["박스"] * len(df), dtype=object)
    for i in range(1, len(df)):
        if h[i] > h[i-1] and l[i] > l[i-1] and c[i] > h[i-1]: out[i] = "상승"
        elif h[i] < h[i-1] and l[i] < l[i-1] and c[i] < l[i-1]: out[i] = "하락"
    return pd.Series(out, index=df.index)
d_state = state(dl)
wk = dl.groupby(pd.Grouper(freq="W-FRI")).agg(High=("High", "max"), Low=("Low", "min"), Close=("Close", "last")).dropna()
w_state = state(wk)
mo = dl.groupby(pd.Grouper(freq="ME")).agg(High=("High", "max"), Low=("Low", "min"), Close=("Close", "last")).dropna()
m_state = state(mo)
def prior(ser, d):
    """d 일 이전에 완성된 마지막 봉의 상태: 일봉=d 직전 거래일, 주/월 = d 가 속한 주·월 이전"""
    ts = pd.Timestamp(d)
    if ser is d_state:
        k = ser.index.searchsorted(ts) - 1
        return ser.iloc[k] if k >= 0 else None
    k = ser.index.searchsorted(ts, side="left") - 1      # 라벨(주 금요일·월말) < d  → 완성된 봉
    if ser is w_state:
        k = ser.index.searchsorted(ts - pd.Timedelta(days=ts.weekday()), side="left") - 1     # d 가 속한 주의 월요일 이전 주
        return ser.iloc[k] if k >= 0 else None
    k = ser.index.searchsorted(ts.replace(day=1), side="left") - 1
    return ser.iloc[k] if k >= 0 else None

# ── ② 매매 (SOXL / SOXX×3)
pb = {m: json.load(open(ROOT / f"research/s_out/e2a_{m}.json"))["pb2"] for m in ("soxl", "soxx")}
print("== W1: ② 성적을 SOXX 일·주·월봉 국면별로 (SOXL 실제 | SOXX×3 합성; 앞/뒤/새 합계 후 앞|뒤)")
for scope, ser in (("일봉(전날)", d_state), ("주봉(전주)", w_state), ("월봉(전월)", m_state)):
    for st_ in ("상승", "박스", "하락"):
        cells = []
        for m in ("soxl", "soxx"):
            sel = [(date.fromisoformat(x[0]), x[1], x[2]) for x in pb[m] if prior(ser, x[0]) == st_]
            cells.append(f"{stat([t[2] for t in sel])} (앞 {stat([t[2] for t in sel if per(t[0])=='앞'])} | 뒤 {stat([t[2] for t in sel if per(t[0])=='뒤'])})")
        print(f"  {scope} {st_}: SOXL {cells[0]} || SOXX {cells[1]}")
print("== 일×주 조합 (SOXL ② 전체)")
for sd in ("상승", "박스", "하락"):
    for sw in ("상승", "박스", "하락"):
        sel = [x[2] for x in pb["soxl"] if prior(d_state, x[0]) == sd and prior(w_state, x[0]) == sw]
        if sel: print(f"  일 {sd} × 주 {sw}: {stat(sel)}")
print("== 방향 × 일봉 국면 (SOXL ②): 롱 / 숏")
for sd in ("상승", "박스", "하락"):
    print(f"  일 {sd}: 롱 {stat([x[2] for x in pb['soxl'] if prior(d_state, x[0]) == sd and x[1] > 0])} | 숏 {stat([x[2] for x in pb['soxl'] if prior(d_state, x[0]) == sd and x[1] < 0])}")
rng = np.random.default_rng(31)
def policy(nm, rest):
    for m in ("soxl", "soxx"):
        allr = [(date.fromisoformat(x[0]), x[1], x[2]) for x in pb[m]]
        keep = [t for t in allr if not rest(t)]; rem = [t for t in allr if rest(t)]
        sims = [sum(t[2] for t in allr) - sum(allr[i][2] for i in rng.choice(len(allr), len(rem), replace=False)) for _ in range(200)] if rem else []
        print(f"  {nm} [{m}]: 정책 {prow(keep)} | 합 {sum(t[2] for t in keep)*100:+.1f}% (원래 {sum(t[2] for t in allr)*100:+.1f}%) | 뺀 {len(rem)}회 {prow(rem)} | 무작위 같은 수 제거 95선 {np.percentile(sims,95)*100 if sims else float('nan'):+.1f}% → {'밖' if sims and sum(t[2] for t in keep) > np.percentile(sims,95) else '구분 안 됨'}")
print("== W1 정책")
policy("a 일봉 한 방향 하락이면 롱 쉼", lambda t: t[1] > 0 and prior(d_state, t[0]) == "하락")
policy("b 일봉 한 방향 상승이면 숏 쉼", lambda t: t[1] < 0 and prior(d_state, t[0]) == "상승")
policy("c 주봉 한 방향 하락이면 롱 쉼", lambda t: t[1] > 0 and prior(w_state, t[0]) == "하락")

# ── SOXX 1분봉 (실제)
df = pd.read_csv(ROOT / "toss_data/soxl_lab/SOXX_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"], encoding="utf-8-sig")
st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
df["d"] = st.dt.date; df["m"] = st.dt.hour * 60 + st.dt.minute - 570
df = df[(df.m >= 0) & (df.m < 390)].sort_values(["d", "m"])
D = {}
for d, x in df.groupby("d"):
    if len(x) >= 330 and x.m.iloc[0] == 0 and d <= date(2026, 10, 12): D[d] = x.reset_index(drop=True)
ds = sorted(D)
def value_area(x, pc):
    tp = ((x.high + x.low + x.close) / 3).to_numpy(); v = x.volume.to_numpy(float)
    step = pc * 0.001; b = np.floor(tp / step).astype(int); lo = b.min()
    prof = np.zeros(b.max() - lo + 1)
    for bi, vi in zip(b - lo, v): prof[bi] += vi
    if prof.sum() <= 0: return None
    poc = int(np.argmax(prof)); tot = prof.sum(); lo_i = hi_i = poc; acc = prof[poc]
    while acc < 0.7 * tot and (lo_i > 0 or hi_i < len(prof) - 1):
        up = prof[hi_i + 1:hi_i + 3].sum() if hi_i < len(prof) - 1 else -1
        dn = prof[max(0, lo_i - 2):lo_i].sum() if lo_i > 0 else -1
        if up >= dn and up >= 0: add = prof[hi_i + 1:hi_i + 3]; hi_i += len(add); acc += add.sum()
        elif dn >= 0: add = prof[max(0, lo_i - 2):lo_i]; lo_i -= len(add); acc += add.sum()
        else: break
    return (lo + lo_i) * step, (lo + hi_i + 1) * step, (lo + poc + 0.5) * step      # VAL, VAH, POC
VA = {}
for i in range(1, len(ds)):
    x = D[ds[i - 1]]; pc = float(x.close.iloc[-1]); r = value_area(x, pc)
    if r: VA[ds[i]] = r
# W3
print("== W3 가치 안 개장 첫 1시간 쉼 (시가가 전 거래일 VAL~VAH 안 → 10:30 ET 이전 시작 ② 신호 쉼)")
inside = {d: (VA[d][0] <= float(D[d].open.iloc[0]) <= VA[d][1]) for d in VA}
print(f"  가치 안 개장 일수 {sum(inside.values())}/{len(inside)} ({np.mean(list(inside.values())):.0%})")
for m in ("soxl", "soxx"):
    allr = [(date.fromisoformat(x[0]), x[1], x[2], x[5]) for x in pb[m]]
    rest = [t for t in allr if inside.get(t[0]) and t[3] < 60]; keep = [t for t in allr if not (inside.get(t[0]) and t[3] < 60)]
    sims = [sum(t[2] for t in allr) - sum(allr[i][2] for i in rng.choice(len(allr), len(rest), replace=False)) for _ in range(200)] if rest else []
    print(f"  [{m}] 정책 {prow(keep)} | 합 {sum(t[2] for t in keep)*100:+.1f}% (원래 {sum(t[2] for t in allr)*100:+.1f}%) | 뺀 {len(rest)}회 {prow(rest)} | 95선 {np.percentile(sims,95)*100 if sims else float('nan'):+.1f}% → {'밖' if sims and sum(t[2] for t in keep) > np.percentile(sims,95) else '구분 안 됨'}")
    in_sig = [t for t in allr if inside.get(t[0])]; out_sig = [t for t in allr if not inside.get(t[0])]
    print(f"      가치 안 개장일 ② 전체 {prow(in_sig)} | 밖 개장일 {prow(out_sig)}")
# W2
def bars5(x):
    g = x.m // 5
    a = x.groupby(g).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), m=("m", "first"))
    return a.reset_index(drop=True)
def w2_day(d, mode):
    val, vah, poc = VA[d]; b = bars5(D[d]); n = len(b)
    state_ = 0; hit = None
    for i in range(n - 1):
        c = b.c.iloc[i]
        if state_ == 0:
            if c < val: state_ = 1           # 롱 후보: VAL 아래 마감
            elif c > vah: state_ = -1
        elif state_ == 1 and c > val:
            e = b.o.iloc[i + 1]; stop = b.l.iloc[:i + 1].min() * 0.999
            if e < vah and e > stop: return 1, i + 1, e, vah, stop, b
            state_ = 0
        elif state_ == -1 and c < vah:
            e = b.o.iloc[i + 1]; stop = b.h.iloc[:i + 1].max() * 1.001
            if e > val and e < stop: return -1, i + 1, e, val, stop, b
            state_ = 0
    return None
def w2_exec(d, s, i0, e, tgt, stop, b):
    x = D[d]; t0 = int(b.m.iloc[i0]); xs = x[x.m >= t0]
    for _, r in xs.iterrows():
        if r.m >= 385: return s * (r.open / e - 1), "EOD"
        if (r.low <= stop) if s > 0 else (r.high >= stop): return s * (stop / e - 1), "STOP"
        if (r.high >= tgt) if s > 0 else (r.low <= tgt): return s * (tgt / e - 1), "HIT"
    return s * (xs.close.iloc[-1] / e - 1), "END"
w2 = []
for d in sorted(VA):
    r = w2_day(d, "x")
    if r is None: continue
    s, i0, e, tgt, stop, b = r; ret, why = w2_exec(d, s, i0, e, tgt, stop, b)
    w2.append((d, s, 3 * ret - 0.0008, why, prior(d_state, d)))
print(f"== W2 VAL 회복→VAH 한 바퀴 (SOXX 좌표 판정, 결과 SOXX×3−0.08%): 신호 {len(w2)}회 / {len(VA)}일")
hits = [t for t in w2 if t[3] == "HIT"]
print(f"  ★ 목표(VAH/VAL) 도달률 = {len(hits)}/{len(w2)} = {len(hits)/max(1,len(w2)):.0%} (강사 주장 80%) | 손절 {sum(1 for t in w2 if t[3]=='STOP')} · 15:55 {sum(1 for t in w2 if t[3] in ('EOD','END'))}")
print("  전체: " + prow(w2)); print(f"  롱 {stat([t[2] for t in w2 if t[1]>0])} | 숏 {stat([t[2] for t in w2 if t[1]<0])}")
box = [t for t in w2 if t[4] == "박스"]
print(f"  박스 국면(전날 일봉)일 때만: 신호 {len(box)}회 도달률 {sum(1 for t in box if t[3]=='HIT')}/{len(box)} = {sum(1 for t in box if t[3]=='HIT')/max(1,len(box)):.0%} | " + prow(box))
for stt in ("상승", "하락"):
    sel = [t for t in w2 if t[4] == stt]; print(f"  전날 일봉 {stt}: {len(sel)}회 도달 {sum(1 for t in sel if t[3]=='HIT')/max(1,len(sel)):.0%} | " + prow(sel))
# 무작위 기준선: 같은 날·진입 봉, 방향 반대로(손절·목표 같은 거리)
def alt(d, s, i0, e, tgt, stop, b):
    tg2 = e - (tgt - e); st2 = e - (stop - e); return w2_exec(d, -s, i0, e, tg2, st2, b)
al = []
for d in sorted(VA):
    r = w2_day(d, "x")
    if r is None: continue
    s, i0, e, tgt, stop, b = r; a = alt(d, s, i0, e, tgt, stop, b); al.append((d, 3 * a[0] - 0.0008))
sims = []
base = np.array([[t[2] for t in w2], [a[1] for a in al]]).T
for _ in range(300): sims.append(base[np.arange(len(base)), rng.integers(0, 2, len(base))].mean())
print(f"  방향 동전 기준선: 평균 {np.mean(sims)*100:+.2f}% 95선 {np.percentile(sims,95)*100:+.2f}% | 실제 {np.mean([t[2] for t in w2])*100:+.2f}%")
json.dump({"w2": [(str(t[0]), t[1], t[2], t[3], t[4]) for t in w2]}, open(ROOT / "research/s_out/w2.json", "w"))
