# -*- coding: utf-8 -*-
"""sw_weight.py — SW 비중 표 (사용자 요청 2026-10-14): S5(종가>5일선)·S7(갭 이어가기)·S8(② 스윙 연장 정책)을 계좌 비중 25%·50%·100% × 3배로. 규칙 숫자 그대로(sw_run.py / sw_s78.py 결과 목록 사용).
계좌 수익률(매매) = 비중 × 3 × 매매수익률(SOXL 가격 %, 비용·펀딩 반영; −100% 이하 불가). 복리·낙폭은 매매 순서대로, 겹치는 매매 없음 가정. 5,000만 도달 = s_mc.sim(레버 L = 비중×3, 시작 2,200만, 93일, 10,000회). ×1 = 지금 빈도, ×4 = 신호 4배."""
import json, sys, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import s_mc
R = json.load(open("research/sw/sw_results.json"))
rules = {"S5 종가>5일선 (일봉 2001~, SOXX 신호·SOXL 매매)": ([t[2] for t in R["S5·X·종가>5일선"]], len(R["S5·X·종가>5일선"]) / 6348)}
for m in ("soxx", "soxl"):
    d = json.load(open(f"research/s_out/sw_s78_{m}.json")); nd = d["ndays"]
    rules[f"S7 갭 이어가기 ({m})"] = ([x[2] for x in d["S7"]], len(d["S7"]) / nd)
    rules[f"S8 ② 연장정책 ({m})"] = ([x[3] for x in d["S8"]], len(d["S8"]) / (nd - 20))
print("규칙 | 비중 | 레버 | 최악 1회(계좌) | 낙폭 | 최종배수(전체 기간) | 4배도달 아님: 도달%/−50%이하% ×1 · ×4 (2,200만→5,000만)")
for nm, (r, rate) in rules.items():
    r = np.array(r)
    for w in (0.2, 0.25, 0.5, 1.0):
        L = 3 * w; acc = np.maximum(-1, L * r); eq = np.cumprod(1 + acc); pk = np.maximum.accumulate(np.r_[1, eq])[1:]
        h1, b1, _ = s_mc.sim(r, rate, 1, L, 10000); h4, b4, _ = s_mc.sim(r, rate, 4, L, 10000)
        print(f"{nm} | {int(w*100)}% | ×{L:.2f} | {acc.min()*100:.1f}% | {((eq/pk-1).min())*100:.0f}% | ×{eq[-1]:.2f} ({len(r)}회, 평균 {r.mean()*100:+.2f}%) | {h1:.1%}/{b1:.0%} · {h4:.1%}/{b4:.0%}")
