# -*- coding: utf-8 -*-
"""s_fidelity.py — 합성 SOXX×3 와 실제 SOXL 의 정규장 분봉 괴리 측정 (트랙 S 도구 검증, 2026-10-13). 숫자 정해 둔 것 없음(서술).
측정: ① 5분·30분·일(시가→종가) 수익률 차이(합성−실제) 평균·표준편차·평균 절대 ② 상관 ③ 날마다 시가→종가 수익률 차이 분포(큰 날 따로, |SOXL 일 수익률|≥5%).
"""
import numpy as np, pandas as pd, tempfile, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import own_lab_s as S
ROOT = S.ROOT
syn = pd.read_csv(S.make_synth(), usecols=["ts_utc", "close"]).rename(columns={"close": "s"})
real = pd.read_csv(ROOT / "toss_data/soxl_lab/SOXL_1m.csv", usecols=["ts_utc", "close"]).rename(columns={"close": "r"})
m = syn.merge(real, on="ts_utc")
st = pd.to_datetime(m.ts_utc, utc=True).dt.tz_convert("America/New_York") - pd.Timedelta(minutes=1)
m["d"] = st.dt.date; m["t"] = st.dt.hour * 60 + st.dt.minute - 570
m = m[(m.t >= 0) & (m.t < 390)]
print("겹치는 정규장 분봉", len(m), "일수", m.d.nunique())
rows = []
for d, x in m.groupby("d"):
    if len(x) < 330: continue
    x = x.set_index("t")
    row = {"d": d}
    for lab, step in (("5", 5), ("30", 30)):
        ts = list(range(0, 390, step)) + [389]
        s = x.s.reindex(ts).ffill(); r = x.r.reindex(ts).ffill()
        row["s" + lab] = (np.log(s).diff().dropna().values); row["r" + lab] = (np.log(r).diff().dropna().values)
    row["sd"] = x.s.iloc[-1] / x.s.iloc[0] - 1; row["rd"] = x.r.iloc[-1] / x.r.iloc[0] - 1
    rows.append(row)
for lab in ("5", "30"):
    s = np.concatenate([r["s" + lab] for r in rows]); r = np.concatenate([r_["r" + lab] for r_ in rows]); dif = s - r
    print(f"{lab}분 수익률(로그): 상관 {np.corrcoef(s, r)[0,1]:.4f} | 차이 평균 {dif.mean()*100:+.4f}% 표준편차 {dif.std()*100:.3f}% 평균절대 {np.abs(dif).mean()*100:.3f}% | 실제 SOXL 변동 표준편차 {r.std()*100:.3f}% (차이/변동 {dif.std()/r.std():.1%})")
sd = np.array([r["sd"] for r in rows]); rd = np.array([r["rd"] for r in rows]); dif = sd - rd
print(f"일(시가→종가) 수익률: 상관 {np.corrcoef(sd, rd)[0,1]:.4f} | 차이 평균 {dif.mean()*100:+.3f}% 표준편차 {dif.std()*100:.3f}% 평균절대 {np.abs(dif).mean()*100:.3f}% 최대절대 {np.abs(dif).max()*100:.2f}%")
big = np.abs(rd) >= 0.05
print(f"  |SOXL 일수익률|≥5% 날 {big.sum()}일: 차이 평균 {dif[big].mean()*100:+.3f}% 평균절대 {np.abs(dif[big]).mean()*100:.3f}% (합성이 실제보다 {'큰' if dif[big].mean()>0 else '작은'} 쪽)")
i = np.argsort(-np.abs(dif))[:3]
print("  괴리 큰 날 3:", [(str(rows[k]['d']), f"합성 {sd[k]*100:+.2f}% 실제 {rd[k]*100:+.2f}%") for k in i])
