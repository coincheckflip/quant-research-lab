# -*- coding: utf-8 -*-
"""[정정 2026-10-14: m=30 에서 close[-1] 참조 버그(미래 정보) 수정 — 첫 실행 결과 폐기] x2_seq.py — x2_lab 상위 규칙(mom30·반대·10:00~12:00 진입)을 '포지션 하나·하루 겹침 없음'으로 현실 집행하고 날 단위로 다시 본 점검(새 규칙 아님, 청산 3개는 x2_lab 상위 3개 그대로).
신호: 진입 시각 30·60·90·120분(10:00~11:30 ET) 직전 30분 QQQ 수익률 |r30| ≥ 0.15% → 반대 방향(오른 뒤 숏·내린 뒤 롱). 보유 중 신호 건너뜀, 청산 뒤 같은 날 다음 진입 시각(11:30 까지)에 다시. 비용 0.08%(노셔널, ×3 가격). 비교: ① 날 단위 부트스트랩 ② 같은 진입의 동전 방향 ③ 월별 ④ 비용 0.12% ⑤ SOXX 에도(같은 규칙·본주 가격 그대로 ×3)."""
import sys, numpy as np, pandas as pd
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
A_END, B_END = date(2025, 9, 30), date(2026, 9, 22)
def load(n):
    df = pd.read_csv(ROOT / f"toss_data/soxl_lab/{n}_1m.csv", usecols=["ts_utc", "open", "high", "low", "close", "volume"], encoding="utf-8-sig")
    st = pd.to_datetime(df.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
    df["d"] = st.dt.date; df["m"] = st.dt.hour * 60 + st.dt.minute - 570
    df = df[(df.m >= 0) & (df.m < 390)]; out = {}
    for d, x in df.groupby("d"):
        if len(x) >= 380 and x.m.iloc[0] == 0:
            x = x.set_index("m").reindex(range(390)).ffill(); out[d] = {k: x[k].to_numpy(float) for k in ("open", "high", "low", "close")}
    return out
def per(d): return "앞" if d <= A_END else ("뒤" if d <= B_END else "새")
def trade(x, m, s, tp, sl, cost, k=3):
    e = x["open"][m]; tgt = e * (1 + s * tp); stp = e * (1 - s * sl)
    for q in range(m, 385):
        h, l = x["high"][q], x["low"][q]
        if (l <= stp) if s > 0 else (h >= stp): return k * (-sl) - cost, q
        if (h >= tgt) if s > 0 else (l <= tgt): return k * tp - cost, q
    return k * s * (x["open"][385] / e - 1) - cost, 385
def run(Q, tp, sl, cost=0.0008, th=0.0015, coin=None, rng=None, ent=(30, 60, 90, 120)):
    out = []
    for d in sorted(Q):
        x = Q[d]; free = 0
        for m in ent:
            if m < free: continue
            r30 = x["close"][m - 1] / (x["close"][m - 31] if m >= 31 else x["open"][0]) - 1
            if abs(r30) < th: continue
            s = -1 if r30 > 0 else 1
            if coin is not None: s = rng.choice([-1, 1])
            r, q = trade(x, m, s, tp, sl, cost); out.append((d, s, r)); free = q + 1
    return out
def f(r):
    r = np.asarray(r, float); return f"{len(r)}회 {np.mean(r>0):.0%} {r.mean()*100:+.2f}%" if len(r) else "0회"
rng = np.random.default_rng(3)
for nm in ("QQQ", "SOXX"):
    Q = load(nm); print(f"=== {nm} (일수 {len(Q)})")
    for tp, sl in ((0.0067, 0.005), (0.005, 0.005), (0.0067, 0.0033)):
        tr = run(Q, tp, sl); r = np.array([t[2] for t in tr]); ds = sorted({t[0] for t in tr})
        byday = {}
        for t in tr: byday.setdefault(t[0], 0.0); byday[t[0]] += t[2]
        dv = np.array([byday[d] for d in ds])
        boot = [rng.choice(dv, len(dv)).mean() for _ in range(2000)]
        coin = [np.mean([t[2] for t in run(Q, tp, sl, coin=True, rng=rng)]) for _ in range(100)]
        mon = {}
        for t in tr: mon.setdefault(t[0].strftime("%Y-%m"), []).append(t[2])
        pos = sum(np.mean(v) > 0 for v in mon.values())
        eq = np.cumprod(1 + np.maximum(-1, r)); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
        print(f" TP{tp*100:.2f}/SL{sl*100:.2f}/15:55: 앞 {f([t[2] for t in tr if per(t[0])=='앞'])} | 뒤 {f([t[2] for t in tr if per(t[0])=='뒤'])} | 새 {f([t[2] for t in tr if per(t[0])=='새'])} | 전체 {f(r)} 롱 {sum(1 for t in tr if t[1]>0)}/숏 {sum(1 for t in tr if t[1]<0)} 하루 {len(r)/len(Q):.2f}회")
        print(f"    날 단위 평균 {dv.mean()*100:+.2f}%(신호 있는 {len(dv)}일) 부트스트랩 95% [{np.percentile(boot,2.5)*100:+.2f}, {np.percentile(boot,97.5)*100:+.2f}] | 같은 진입 동전 방향 평균 {np.mean(coin)*100:+.2f}% 95선 {np.percentile(coin,95)*100:+.2f}% | 양수 월 {pos}/{len(mon)} | 3배 복리 ×{eq[-1]:.2f} 낙폭 {((eq/pk-1).min())*100:.0f}% 최악 {r.min()*100:+.1f}% 승 {np.mean(r>0):.0%}")
        tr2 = run(Q, tp, sl, cost=0.0012); print(f"    비용 0.12%: 앞 {f([t[2] for t in tr2 if per(t[0])=='앞'])} 뒤 {f([t[2] for t in tr2 if per(t[0])=='뒤'])}")
        if nm == "QQQ": tr3 = run(Q, tp, sl, th=0.0025); print(f"    (참고) 문턱 |r30|≥0.25%: 앞 {f([t[2] for t in tr3 if per(t[0])=='앞'])} 뒤 {f([t[2] for t in tr3 if per(t[0])=='뒤'])}")
