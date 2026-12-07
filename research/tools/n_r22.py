# -*- coding: utf-8 -*-
"""n_r22.py — m074 새 날짜(2026-09-23~) 오전 방향 vs 오후 방향 목록 (정보). 오전 = 09:30 시가→11:59 종가, 오후 = 12:00 시가→15:55 종가. 되돌림=부호 반대."""
import sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import n_r2 as R2
n = rv = 0
for D in R2.load_days():
    if D["d"] < date(2026, 9, 23): continue
    r = D["rth"]; m = r[r.t < 720]; p = r[r.t >= 720]
    if p.empty: continue
    am = float(m.close.iloc[-1]) / float(m.open.iloc[0]) - 1; pm = float(p.close.iloc[-1]) / float(p.open.iloc[0]) - 1
    n += 1; rv += (am * pm < 0)
    print(D["d"], f"오전 {am*100:+.2f}% 오후 {pm*100:+.2f}% {'되돌림' if am*pm<0 else '이어감'}")
print(f"되돌림 {rv}/{n}")
