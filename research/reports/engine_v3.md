# 탐색 엔진 v3 — 세션 요약 (2026-10-05 11:52 KST)

## 사용자가 결정할 것
없음. 통과 없음. (`research/search/search_report.md` 는 아직 없음 — 사용자 PC 무작위 탐색 결과가 push 되지 않아 옮길 것이 없다.)

## 대표 워크포워드(6개월·lcb·5개) vs ②
**v3 대표 oos 84회 · +28.2R · 평균 +0.336R · 낙폭 −15.5R** vs ② oos 124회 · +29.8R → 합계 못 이김, 매매 84<110, 낙폭 −15.5<−10R → **불통과**. 앞 구간 −2.0R · 뒤 +30.2R (고지만). (v2: 88회 +30.5R.)
- 이번 추가 부품(v3): 날 필터 5개 — vix_hi · vix_calm(전날 VIX 종가가 직전 20일 평균 위/아래) · vix9_fear(전날 VIX9D/VIX>1) · earn_react · not_earn_react(NVDA·AMD·AVGO 발표 다음 거래일). 모두 전날 종가까지의 정보(data_ext). 조합 164,268→209,898. ② 재현 124회 +29.8R 유지 확인.
- 대표 규칙 불변. 다양성 선택 별도 줄: 132회 +3.5R(낙폭 −29.2R) — 대표보다 나쁨.

## 전진 시험 (새 날짜 2026-09-23~10-02, 8거래일)
- 엔진 v2 대표: 1회 −1.05R(09-24). ② 1회 −1.05R(09-23).
- 트랙 H: ② 1회 −1.1R · h121 1회 −0.02R · h113 0회 · h118 4회 평균 −0.56R 합계 −2.2R · h101 0회 (15거래일 미만, 판정 보류).

---
# 탐색 엔진 v3 보고서

조합 209,898개 · 날짜 2024-12-13 ~ 2026-09-22 (443일) · 비용 왕복 0.08% · 지정가는 닿아야 체결 · 하루 1회 · 15:55 청산

## 기준선 (엔진 안의 ② 근사)
- PB2|MKT|BAR2|all|both|TP3_120: 전체 150회 · 합계 +23.7R · 평균 +0.158R · 승률 47% · 낙폭 -10.6R · t 1.59
  - oos 124회 · 합계 +29.8R · 평균 +0.240R · 승률 49% · 낙폭 -5.8R · t 2.16 · 앞 37회 · 합계 +0.0R · 평균 +0.001R · 승률 35% · 낙폭 -5.8R · t 0.00 · 뒤 87회 · 합계 +29.8R · 평균 +0.342R · 승률 55% · 낙폭 -4.7R · t 2.52

## 워크포워드 — 매달 직전 성적만 보고 고른 조합의 다음 달 성적 (표본 밖)

| 학습 창 | 점수 | 고르는 수 | oos 전체 | 앞 2025-04~09 | 뒤 2025-10~ |
|---|---|---|---|---|---|
| 3개월 | sum | 1 | 129회 · 합계 -39.0R · 평균 -0.302R · 승률 18% · 낙폭 -46.2R · t -1.79 | 41회 · 합계 -10.1R · 평균 -0.247R · 승률 20% · 낙폭 -14.8R · t -0.81 | 88회 · 합계 -28.9R · 평균 -0.328R · 승률 17% · 낙폭 -31.3R · t -1.61 |
| 3개월 | sum | 5 | 214회 · 합계 +0.4R · 평균 +0.002R · 승률 21% · 낙폭 -36.2R · t 0.01 | 59회 · 합계 -3.6R · 평균 -0.060R · 승률 24% · 낙폭 -16.0R · t -0.24 | 155회 · 합계 +3.9R · 평균 +0.025R · 승률 21% · 낙폭 -36.2R · t 0.09 |
| 3개월 | sum | 20 | 277회 · 합계 +18.6R · 평균 +0.067R · 승률 26% · 낙폭 -31.3R · t 0.39 | 86회 · 합계 +8.2R · 평균 +0.095R · 승률 30% · 낙폭 -12.7R · t 0.42 | 191회 · 합계 +10.5R · 평균 +0.055R · 승률 24% · 낙폭 -31.3R · t 0.24 |
| 3개월 | lcb | 1 | 53회 · 합계 +1.0R · 평균 +0.018R · 승률 19% · 낙폭 -22.6R · t 0.04 | 15회 · 합계 +3.2R · 평균 +0.212R · 승률 27% · 낙폭 -8.1R · t 0.32 | 38회 · 합계 -2.2R · 평균 -0.058R · 승률 16% · 낙폭 -22.6R · t -0.11 |
| 3개월 | lcb | 5 | 92회 · 합계 +28.1R · 평균 +0.305R · 승률 28% · 낙폭 -13.4R · t 0.98 | 34회 · 합계 +10.3R · 평균 +0.304R · 승률 35% · 낙폭 -4.4R · t 0.91 | 58회 · 합계 +17.7R · 평균 +0.306R · 승률 24% · 낙폭 -13.4R · t 0.67 |
| 3개월 | lcb | 20 | 171회 · 합계 +23.9R · 평균 +0.140R · 승률 34% · 낙폭 -23.1R · t 0.88 | 59회 · 합계 +12.0R · 평균 +0.204R · 승률 37% · 낙폭 -6.5R · t 0.83 | 112회 · 합계 +11.8R · 평균 +0.106R · 승률 32% · 낙폭 -23.1R · t 0.51 |
| 6개월 | sum | 1 | 117회 · 합계 +3.8R · 평균 +0.033R · 승률 20% · 낙폭 -36.0R · t 0.10 | 40회 · 합계 +2.7R · 평균 +0.067R · 승률 25% · 낙폭 -10.2R · t 0.20 | 77회 · 합계 +1.2R · 평균 +0.015R · 승률 17% · 낙폭 -36.0R · t 0.03 |
| 6개월 | sum | 5 | 189회 · 합계 +8.2R · 평균 +0.043R · 승률 21% · 낙폭 -67.2R · t 0.16 | 51회 · 합계 +1.5R · 평균 +0.028R · 승률 25% · 낙폭 -10.9R · t 0.10 | 138회 · 합계 +6.7R · 평균 +0.049R · 승률 20% · 낙폭 -67.2R · t 0.14 |
| 6개월 | sum | 20 | 264회 · 합계 +15.1R · 평균 +0.057R · 승률 27% · 낙폭 -44.0R · t 0.31 | 73회 · 합계 +11.2R · 평균 +0.154R · 승률 32% · 낙폭 -10.8R · t 0.59 | 191회 · 합계 +3.8R · 평균 +0.020R · 승률 26% · 낙폭 -44.0R · t 0.09 |
| 6개월 | lcb | 1 | 42회 · 합계 +22.4R · 평균 +0.534R · 승률 26% · 낙폭 -13.1R · t 0.92 | 9회 · 합계 +6.2R · 평균 +0.694R · 승률 33% · 낙폭 -4.0R · t 0.66 | 33회 · 합계 +16.2R · 평균 +0.491R · 승률 24% · 낙폭 -13.1R · t 0.71 |
| 6개월 | lcb | 5 | 84회 · 합계 +28.2R · 평균 +0.336R · 승률 30% · 낙폭 -15.5R · t 1.05 | 28회 · 합계 -2.0R · 평균 -0.072R · 승률 21% · 낙폭 -11.9R · t -0.18 | 56회 · 합계 +30.2R · 평균 +0.540R · 승률 34% · 낙폭 -9.7R · t 1.23 |
| 6개월 | lcb | 20 | 152회 · 합계 +34.5R · 평균 +0.227R · 승률 29% · 낙폭 -17.1R · t 1.00 | 57회 · 합계 -4.1R · 평균 -0.072R · 승률 23% · 낙폭 -14.9R · t -0.30 | 95회 · 합계 +38.6R · 평균 +0.406R · 승률 33% · 낙폭 -13.8R · t 1.22 |
| 12개월 | sum | 1 | 116회 · 합계 +8.8R · 평균 +0.076R · 승률 20% · 낙폭 -29.4R · t 0.23 | 48회 · 합계 -0.1R · 평균 -0.001R · 승률 25% · 낙폭 -10.2R · t -0.00 | 68회 · 합계 +8.8R · 평균 +0.130R · 승률 16% · 낙폭 -22.1R · t 0.25 |
| 12개월 | sum | 5 | 202회 · 합계 -22.5R · 평균 -0.111R · 승률 22% · 낙폭 -53.4R · t -0.63 | 57회 · 합계 +0.6R · 평균 +0.010R · 승률 26% · 낙폭 -11.3R · t 0.04 | 145회 · 합계 -23.0R · 평균 -0.159R · 승률 20% · 낙폭 -53.4R · t -0.71 |
| 12개월 | sum | 20 | 258회 · 합계 -7.9R · 평균 -0.031R · 승률 26% · 낙폭 -47.3R · t -0.23 | 67회 · 합계 +10.5R · 평균 +0.157R · 승률 27% · 낙폭 -11.5R · t 0.55 | 191회 · 합계 -18.4R · 평균 -0.096R · 승률 26% · 낙폭 -47.3R · t -0.65 |
| 12개월 | lcb | 1 | 23회 · 합계 +6.7R · 평균 +0.290R · 승률 26% · 낙폭 -7.6R · t 0.55 | 9회 · 합계 +6.2R · 평균 +0.694R · 승률 33% · 낙폭 -4.0R · t 0.66 | 14회 · 합계 +0.4R · 평균 +0.031R · 승률 21% · 낙폭 -5.5R · t 0.05 |
| 12개월 | lcb | 5 | 56회 · 합계 +4.0R · 평균 +0.072R · 승률 27% · 낙폭 -11.1R · t 0.26 | 28회 · 합계 +0.5R · 평균 +0.017R · 승률 25% · 낙폭 -11.0R · t 0.04 | 28회 · 합계 +3.6R · 평균 +0.127R · 승률 29% · 낙폭 -7.4R · t 0.33 |
| 12개월 | lcb | 20 | 108회 · 합계 -12.7R · 평균 -0.118R · 승률 23% · 낙폭 -30.4R · t -0.71 | 52회 · 합계 -4.6R · 평균 -0.089R · 승률 25% · 낙폭 -16.2R · t -0.36 | 56회 · 합계 -8.1R · 평균 -0.145R · 승률 21% · 낙폭 -15.9R · t -0.65 |

별도 줄 — 다양성 선택(6개월·lcb·진입 다른 5개): oos 132회 · 합계 +3.5R · 평균 +0.027R · 승률 27% · 낙폭 -29.2R · t 0.12 · 앞 38회 · 합계 -3.2R · 평균 -0.084R · 승률 26% · 낙폭 -15.9R · t -0.27 · 뒤 94회 · 합계 +6.7R · 평균 +0.072R · 승률 27% · 낙폭 -18.0R · t 0.25

선택 규칙 18가지를 다 보여 준다(이것도 고르면 착시). 미리 정한 대표값 = **6개월 · lcb · 5개**.

### 대표 워크포워드(6개월·lcb·5개)가 달마다 고른 조합

- 2025-04: NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_TRAIL / NOISE|MKT|FIX1.5|atr_lo|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / NOISE|MKT|FIX1.5|atr_lo|both|PYR_TRAIL / ORB30|LIM_VWAP|FIX1.5|gap_out_range|both|PYR_TRAIL
- 2025-05: NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / ORB30|LIM_VWAP|BAR3|atr_lo|both|PYR_TRAIL / ORB30|LIM_VWAP|BAR3|atr_lo|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_EOD
- 2025-06: NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_EOD / HOD|MKT|BAR|rvol30>=1.3|regime50|EOD
- 2025-07: MOM60|LIM-0.1%|FIX1.5|prev_nr7|regime50|PYR_TRAIL / MOM60|MKT|FIX1.5|prev_nr7|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / HOD|MKT|BAR|rvol30>=1.3|regime50|EOD
- 2025-08: MOM60|LIM-0.1%|FIX1.5|prev_nr7|regime50|PYR_TRAIL / MOM60|MKT|FIX1.5|prev_nr7|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|LIM-0.1%|FIX2.5|rvol30>=1.3|regime50|PYR_EOD
- 2025-09: GAPGO|LIM-0.1%|BAR|prev_down|regime50|T30 / GAPGO|LIM-0.1%|FIX1.5|ret5_cold|regime50|TP5_EOD / GAPGO|MKT|FIX1.5|ret5_cold|regime50|TP5_EOD / NOISE|LIM-0.1%|FIX2.5|vix9_fear|both|PYR_EOD / NOISE|LIM-0.1%|FIX2.5|dow_ex_mon_fri|regime50|PYR_EOD
- 2025-10: NOISE|LIM-0.1%|FIX2.5|vix9_fear|both|PYR_EOD / NOISE|MKT|FIX2.5|vix9_fear|both|PYR_EOD / NOISE|LIM-0.1%|FIX2.5|rvol30>=1.3|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX2.5|rvol30>=1.3|both|PYR_EOD
- 2025-11: VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|TP5_EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|HALF2_BE / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|TP2_120 / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD
- 2025-12: VWAP_RECLAIM|MKT|BAR|prev_nr7|both|PYR_EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD / PB2_ALLDAY|MKT|BAR|atr_lo|both|T90 / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD
- 2026-01: VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD / PB2_ALLDAY|LIM-0.1%|FIX1.5|atr_lo|both|EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD / PB2_ALLDAY|LIM_VWAP|BAR|ret5_cold|both|T30
- 2026-02: NOISE|LIM_VWAP|BAR|all|both|TP2_120 / NOISE|LIM_VWAP|BAR|not_earn_react|both|TP2_120 / NOISE|LIM_VWAP|BAR|gap>=1%|both|TP2_120 / NOISE|LIM_VWAP|BAR|move30>=1.5%|both|TP2_120 / HOD|MKT|BAR|gap_in_range|long|PYR_EOD
- 2026-03: PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|FIX1.5|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|TP5_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|TP5_EOD
- 2026-04: PB2|LIM-0.1%|FIX1.5|ret5_cold|regime50|PYR_EOD / D001|LIM-0.1%|BAR2|ret5_cold|regime50|PYR_EOD / D001|LIM-0.1%|BAR3|ret5_cold|regime50|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD
- 2026-05: D001|LIM_VWAP|BAR|rvol30<1|both|PYR_EOD / PB2|LIM-0.1%|BAR3|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD
- 2026-06: PB2|LIM-0.1%|FIX1.5|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2_ALLDAY|MKT|FIX1.5|ret5_cold|regime50|PYR_EOD / PB2_ALLDAY|MKT|BAR2|ret5_cold|regime50|PYR_EOD
- 2026-07: MOM60|LIM_VWAP|FIX1.5|gap_out_range|regime50|PYR_EOD / MOM60|LIM_VWAP|FIX1.5|gap_out_range|regime50|EOD / MOM60|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD / PB2|LIM-0.1%|BAR2|prev_down|regime50|PYR_TRAIL / PB2|LIM-0.1%|BAR3|prev_down|regime50|PYR_TRAIL
- 2026-08: PB2|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR2|prev_down|regime50|PYR_TRAIL / PB2|LIM-0.1%|BAR3|prev_down|regime50|PYR_TRAIL / D001|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL
- 2026-09: MOM60|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD / D001|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / D001|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR3|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|gap_in_range|regime50|PYR_EOD

## 표본 안 상위 30 (전 기간 합계, 매매 ≥ 100) — 5만 개 중 1등이라 대부분 운. 참고만

| 조합 (진입|체결|손절|필터|방향|청산) | 전체 | 2024-10~25-03 | 앞 | 뒤 |
|---|---|---|---|---|
| HOD|LIM-0.1%|BAR|vix_hi|both|PYR_EOD | 118회 · 합계 +79.8R · 평균 +0.676R · 승률 19% · 낙폭 -20.5R · t 1.31 | +5.5R | -17.1R | +91.3R |
| NOISE|MKT|FIX1.5|gap_in_range|both|PYR_EOD | 121회 · 합계 +68.4R · 평균 +0.566R · 승률 28% · 낙폭 -16.3R · t 1.51 | +25.2R | +25.9R | +17.3R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|T60 | 167회 · 합계 +64.6R · 평균 +0.387R · 승률 38% · 낙폭 -22.5R · t 2.05 | -2.1R | -11.2R | +77.9R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|T60 | 167회 · 합계 +62.9R · 평균 +0.377R · 승률 39% · 낙폭 -22.6R · t 2.01 | -4.3R | -11.4R | +78.6R |
| NOISE|LIM-0.1%|FIX1.5|gap_in_range|both|PYR_EOD | 113회 · 합계 +59.0R · 평균 +0.522R · 승률 28% · 낙폭 -14.9R · t 1.42 | +26.8R | +29.7R | +2.5R |
| HOD|LIM-0.1%|BAR|vix_hi|both|T90 | 118회 · 합계 +58.4R · 평균 +0.495R · 승률 41% · 낙폭 -6.7R · t 2.16 | +13.1R | +10.3R | +35.0R |
| HOD|MKT|BAR|vix_hi|both|PYR_EOD | 127회 · 합계 +57.4R · 평균 +0.452R · 승률 20% · 낙폭 -28.7R · t 1.05 | -0.5R | -19.6R | +77.6R |
| MOM60|MKT|FIX1.5|atr_lo|both|PYR_EOD | 114회 · 합계 +55.3R · 평균 +0.485R · 승률 27% · 낙폭 -18.7R · t 1.55 | +35.9R | +10.0R | +9.4R |
| MOM60|LIM-0.1%|FIX1.5|atr_lo|both|PYR_EOD | 107회 · 합계 +54.8R · 평균 +0.512R · 승률 25% · 낙폭 -17.1R · t 1.53 | +34.5R | +8.2R | +12.0R |
| MOM60|MKT|FIX1.5|vix_calm|both|PYR_EOD | 172회 · 합계 +53.7R · 평균 +0.312R · 승률 28% · 낙폭 -17.6R · t 1.39 | +20.3R | +12.2R | +21.2R |
| HOD|LIM-0.1%|BAR|vix_hi|both|TRAIL_VWAP | 118회 · 합계 +53.6R · 평균 +0.454R · 승률 27% · 낙폭 -12.0R · t 1.42 | +3.2R | +3.0R | +47.4R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|T90 | 167회 · 합계 +53.0R · 평균 +0.317R · 승률 35% · 낙폭 -26.8R · t 1.57 | -5.2R | -9.8R | +67.9R |
| MOM60|LIM-0.1%|FIX1.5|vix_calm|both|PYR_EOD | 158회 · 합계 +52.9R · 평균 +0.335R · 승률 25% · 낙폭 -19.6R · t 1.34 | +18.5R | +7.3R | +27.1R |
| HOD|LIM-0.1%|BAR|vix_hi|both|EOD | 118회 · 합계 +52.0R · 평균 +0.440R · 승률 27% · 낙폭 -12.4R · t 1.38 | +3.1R | +2.6R | +46.3R |
| MOM60|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL | 107회 · 합계 +51.1R · 평균 +0.477R · 승률 38% · 낙폭 -14.8R · t 1.78 | +40.3R | +11.5R | -0.7R |
| MOM60|MKT|FIX1.5|atr_lo|both|PYR_TRAIL | 114회 · 합계 +50.7R · 평균 +0.445R · 승률 37% · 낙폭 -16.1R · t 1.77 | +41.4R | +14.1R | -4.8R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|TRAIL_ATR | 167회 · 합계 +49.2R · 평균 +0.295R · 승률 34% · 낙폭 -23.0R · t 1.60 | -4.2R | -5.6R | +59.1R |
| NOISE|MKT|FIX1.5|prev_down|both|PYR_EOD | 103회 · 합계 +48.8R · 평균 +0.474R · 승률 23% · 낙폭 -17.9R · t 1.15 | +16.9R | +18.5R | +13.4R |
| HOD|LIM-0.1%|FIX1.5|vix_hi|both|T90 | 120회 · 합계 +48.5R · 평균 +0.404R · 승률 51% · 낙폭 -6.7R · t 2.18 | +13.2R | +3.1R | +32.3R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|T90 | 167회 · 합계 +47.9R · 평균 +0.287R · 승률 35% · 낙폭 -28.7R · t 1.44 | -7.9R | -11.6R | +67.5R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|PYR_TRAIL | 167회 · 합계 +47.9R · 평균 +0.287R · 승률 22% · 낙폭 -38.2R · t 0.94 | -13.0R | -8.7R | +69.6R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|TRAIL_ATR | 167회 · 합계 +47.6R · 평균 +0.285R · 승률 34% · 낙폭 -24.3R · t 1.55 | -4.5R | -6.7R | +58.7R |
| NOISE|MKT|FIX2.5|gap_in_range|both|PYR_EOD | 121회 · 합계 +47.5R · 평균 +0.392R · 승률 35% · 낙폭 -9.5R · t 1.65 | +11.8R | +20.3R | +15.4R |
| HOD|MKT|BAR|vix_hi|both|T90 | 127회 · 합계 +47.1R · 평균 +0.371R · 승률 41% · 낙폭 -7.2R · t 1.90 | +11.0R | +10.0R | +26.1R |
| VWAP2SD_FADE|LIM_VWAP|BAR|vix_calm|both|PYR_EOD | 212회 · 합계 +46.8R · 평균 +0.221R · 승률 21% · 낙폭 -45.6R · t 0.72 | -17.4R | -4.0R | +68.2R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|PYR_TRAIL | 167회 · 합계 +46.8R · 평균 +0.280R · 승률 22% · 낙폭 -38.9R · t 0.92 | -12.5R | -10.0R | +69.3R |
| D001|LIM-0.1%|BAR2|vix_calm|both|PYR_TRAIL | 123회 · 합계 +46.5R · 평균 +0.378R · 승률 40% · 낙폭 -10.9R · t 1.99 | -2.8R | -3.5R | +52.8R |
| VWAP2SD_FADE|MKT|BAR|vix_calm|both|PYR_EOD | 212회 · 합계 +46.3R · 평균 +0.218R · 승률 21% · 낙폭 -46.1R · t 0.72 | -16.9R | -5.1R | +68.4R |
| D001|LIM-0.1%|BAR3|vix_calm|both|PYR_TRAIL | 124회 · 합계 +45.9R · 평균 +0.370R · 승률 40% · 낙폭 -10.9R · t 1.96 | -2.8R | -3.5R | +52.1R |
| D001|LIM-0.1%|BAR2|gap>=1%|both|T60 | 181회 · 합계 +45.8R · 평균 +0.253R · 승률 51% · 낙폭 -9.9R · t 2.50 | -3.9R | -2.0R | +51.7R |

## 부품별 평균 기여 (그 부품을 가진 모든 조합의 매매당 평균 R, 전 기간)

- **진입**: PB2 +0.115 · D001 +0.070 · PB2_ALLDAY +0.067 · NOISE +0.061 · MOM60 +0.046 · HOD -0.009 · ORB30 -0.034 · RSI_PB -0.047 · VWAP_RECLAIM -0.051 · EMA_PB -0.061 · DRIVE_PB -0.067 · VWAP2SD_FADE -0.074 · GAPGO -0.085
- **체결**: LIM_VWAP -0.016 · LIM-0.1% -0.017 · MKT -0.018
- **손절**: ATR0.4 +0.014 · FIX2.5 +0.004 · BAR2 -0.010 · FIX1.5 -0.012 · BAR3 -0.013 · BAR -0.079
- **날 필터**: earn_react +0.138 · ib30_wide +0.085 · rvol30>=1.3 +0.029 · move30>=1.5% +0.015 · atr_lo -0.002 · rvol30<1 -0.007 · ret5_cold -0.007 · vix_calm -0.013 · gap_out_range -0.014 · dow_tue_thu -0.017 · dow_ex_mon_fri -0.017 · gap>=1% -0.019 · prev_up -0.020 · vix9_fear -0.021 · ret5_hot -0.022 · all -0.025 · prev_down -0.032 · not_earn_react -0.034 · gap_in_range -0.036 · atr_hi -0.039 · prev_nr7 -0.043 · vix_hi -0.043 · gap<1% -0.061
- **방향**: regime50 +0.014 · both -0.018 · long -0.045
- **청산**: T90 +0.009 · TP3_120 +0.009 · TP2_120 +0.005 · T60 +0.003 · TRAIL_ATR -0.008 · BE3 -0.012 · TP5_EOD -0.013 · T30 -0.014 · HALF2_BE -0.024 · EOD -0.026 · TRAIL_VWAP -0.029 · PYR_TRAIL -0.038 · PYR_EOD -0.085
