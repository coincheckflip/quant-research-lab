# 탐색 엔진 v4 — 세션 요약 (2026-10-05 14:01 UTC 세션)

## 사용자가 결정할 것
없음. 통과 없음. (`research/search/search_report.md` 는 아직 없음 — 사용자 PC 무작위 탐색 결과가 push 되지 않아 옮길 것이 없다.)

## 대표 워크포워드(6개월·lcb·5개) vs ②
**v4 대표 oos 86회 · +31.6R · 평균 +0.367R · 낙폭 −12.2R** vs ② oos 124회 · +29.8R → 합계는 ② 초과(+1.8R)지만 매매 86<110, 낙폭 −12.2<−10R → **불통과**. 앞 구간 −1.9R · 뒤 +33.5R (고지만). (v3: 84회 +28.2R.) 다양성 선택 별도 줄: 141회 −5.6R(낙폭 −30.7R).
- 이번 추가 부품(v4): 진입 3개 — VOL_SURGE(5분봉 거래량 직전20봉 평균 3배 + 몸통 방향 추종) · OR15_FAIL(개장 15분 범위 이탈 후 종가 복귀 반전) · FIRST5_DIR(첫 5분봉 방향 따라가기, 되돌림 후 순방향 마감·VWAP 위). 모두 신호 봉 마감 후 진입. 조합 209,898→258,336. ② 재현 124회 +29.8R 유지 확인.
- 대표가 달마다 고르는 조합이 바뀌는 점(2025-06에 VOL_SURGE 채택)·낙폭 개선 여부는 아래 본문 참조. 합계 +1.8R 차이는 잡음 수준(표본 86회).

## 전진 시험 (새 날짜 2026-09-23~10-02, 8거래일)
- 엔진 대표: 1회 −1.05R(09-24). ② 1회 −1.05R. 트랙 H: ② 1회 −1.1R · h121 1회 −0.02R · h113 0회 · h118 4회 평균 −0.56R 합계 −2.2R · h101 0회 (15거래일 미만, 판정 보류).

---
# 탐색 엔진 v4 보고서

조합 258,336개 · 날짜 2024-12-13 ~ 2026-09-22 (443일) · 비용 왕복 0.08% · 지정가는 닿아야 체결 · 하루 1회 · 15:55 청산

## 기준선 (엔진 안의 ② 근사)
- PB2|MKT|BAR2|all|both|TP3_120: 전체 150회 · 합계 +23.7R · 평균 +0.158R · 승률 47% · 낙폭 -10.6R · t 1.59
  - oos 124회 · 합계 +29.8R · 평균 +0.240R · 승률 49% · 낙폭 -5.8R · t 2.16 · 앞 37회 · 합계 +0.0R · 평균 +0.001R · 승률 35% · 낙폭 -5.8R · t 0.00 · 뒤 87회 · 합계 +29.8R · 평균 +0.342R · 승률 55% · 낙폭 -4.7R · t 2.52

## 워크포워드 — 매달 직전 성적만 보고 고른 조합의 다음 달 성적 (표본 밖)

| 학습 창 | 점수 | 고르는 수 | oos 전체 | 앞 2025-04~09 | 뒤 2025-10~ |
|---|---|---|---|---|---|
| 3개월 | sum | 1 | 130회 · 합계 -35.6R · 평균 -0.274R · 승률 19% · 낙폭 -42.7R · t -1.63 | 42회 · 합계 -6.7R · 평균 -0.159R · 승률 24% · 낙폭 -11.4R · t -0.53 | 88회 · 합계 -28.9R · 평균 -0.328R · 승률 17% · 낙폭 -31.3R · t -1.61 |
| 3개월 | sum | 5 | 217회 · 합계 -17.2R · 평균 -0.079R · 승률 24% · 낙폭 -44.1R · t -0.40 | 59회 · 합계 -3.1R · 평균 -0.053R · 승률 27% · 낙폭 -15.6R · t -0.21 | 158회 · 합계 -14.0R · 평균 -0.089R · 승률 22% · 낙폭 -44.1R · t -0.35 |
| 3개월 | sum | 20 | 287회 · 합계 +8.0R · 평균 +0.028R · 승률 25% · 낙폭 -37.1R · t 0.17 | 90회 · 합계 +8.1R · 평균 +0.090R · 승률 30% · 낙폭 -12.7R · t 0.42 | 197회 · 합계 -0.1R · 평균 -0.001R · 승률 22% · 낙폭 -37.1R · t -0.00 |
| 3개월 | lcb | 1 | 48회 · 합계 -17.2R · 평균 -0.359R · 승률 15% · 낙폭 -23.1R · t -1.19 | 15회 · 합계 +3.2R · 평균 +0.212R · 승률 27% · 낙폭 -8.1R · t 0.32 | 33회 · 합계 -20.4R · 평균 -0.618R · 승률 9% · 낙폭 -22.8R · t -1.94 |
| 3개월 | lcb | 5 | 95회 · 합계 +22.2R · 평균 +0.234R · 승률 27% · 낙폭 -19.0R · t 0.79 | 34회 · 합계 +10.3R · 평균 +0.304R · 승률 35% · 낙폭 -4.4R · t 0.91 | 61회 · 합계 +11.9R · 평균 +0.195R · 승률 23% · 낙폭 -19.0R · t 0.46 |
| 3개월 | lcb | 20 | 179회 · 합계 +24.8R · 평균 +0.139R · 승률 35% · 낙폭 -22.4R · t 0.93 | 64회 · 합계 +14.9R · 평균 +0.233R · 승률 41% · 낙폭 -5.9R · t 1.02 | 115회 · 합계 +9.8R · 평균 +0.086R · 승률 31% · 낙폭 -22.4R · t 0.44 |
| 6개월 | sum | 1 | 117회 · 합계 +3.8R · 평균 +0.033R · 승률 20% · 낙폭 -36.0R · t 0.10 | 40회 · 합계 +2.7R · 평균 +0.067R · 승률 25% · 낙폭 -10.2R · t 0.20 | 77회 · 합계 +1.2R · 평균 +0.015R · 승률 17% · 낙폭 -36.0R · t 0.03 |
| 6개월 | sum | 5 | 184회 · 합계 -0.3R · 평균 -0.002R · 승률 21% · 낙폭 -67.2R · t -0.01 | 51회 · 합계 +1.5R · 평균 +0.028R · 승률 25% · 낙폭 -10.9R · t 0.10 | 133회 · 합계 -1.7R · 평균 -0.013R · 승률 20% · 낙폭 -67.2R · t -0.04 |
| 6개월 | sum | 20 | 271회 · 합계 -9.0R · 평균 -0.033R · 승률 25% · 낙폭 -46.7R · t -0.21 | 71회 · 합계 +11.8R · 평균 +0.166R · 승률 25% · 낙폭 -15.3R · t 0.55 | 200회 · 합계 -20.7R · 평균 -0.104R · 승률 24% · 낙폭 -46.7R · t -0.55 |
| 6개월 | lcb | 1 | 42회 · 합계 +22.4R · 평균 +0.534R · 승률 26% · 낙폭 -13.1R · t 0.92 | 9회 · 합계 +6.2R · 평균 +0.694R · 승률 33% · 낙폭 -4.0R · t 0.66 | 33회 · 합계 +16.2R · 평균 +0.491R · 승률 24% · 낙폭 -13.1R · t 0.71 |
| 6개월 | lcb | 5 | 86회 · 합계 +31.6R · 평균 +0.367R · 승률 30% · 낙폭 -12.2R · t 1.16 | 32회 · 합계 -1.9R · 평균 -0.061R · 승률 22% · 낙폭 -11.8R · t -0.16 | 54회 · 합계 +33.5R · 평균 +0.621R · 승률 35% · 낙폭 -6.4R · t 1.37 |
| 6개월 | lcb | 20 | 157회 · 합계 +40.2R · 평균 +0.256R · 승률 30% · 낙폭 -13.8R · t 1.16 | 63회 · 합계 -1.1R · 평균 -0.018R · 승률 25% · 낙폭 -13.1R · t -0.08 | 94회 · 합계 +41.3R · 평균 +0.439R · 승률 33% · 낙폭 -13.8R · t 1.31 |
| 12개월 | sum | 1 | 127회 · 합계 +5.8R · 평균 +0.046R · 승률 20% · 낙폭 -29.4R · t 0.15 | 48회 · 합계 -0.1R · 평균 -0.001R · 승률 25% · 낙폭 -10.2R · t -0.00 | 79회 · 합계 +5.9R · 평균 +0.075R · 승률 16% · 낙폭 -22.1R · t 0.16 |
| 12개월 | sum | 5 | 218회 · 합계 -12.5R · 평균 -0.057R · 승률 21% · 낙폭 -51.3R · t -0.29 | 57회 · 합계 +0.6R · 평균 +0.010R · 승률 26% · 낙폭 -11.3R · t 0.04 | 161회 · 합계 -13.1R · 평균 -0.081R · 승률 19% · 낙폭 -51.3R · t -0.33 |
| 12개월 | sum | 20 | 261회 · 합계 -5.0R · 평균 -0.019R · 승률 26% · 낙폭 -43.1R · t -0.14 | 67회 · 합계 +15.0R · 평균 +0.223R · 승률 25% · 낙폭 -12.0R · t 0.71 | 194회 · 합계 -19.9R · 평균 -0.103R · 승률 26% · 낙폭 -43.1R · t -0.68 |
| 12개월 | lcb | 1 | 17회 · 합계 +5.1R · 평균 +0.298R · 승률 24% · 낙폭 -5.8R · t 0.47 | 9회 · 합계 +6.3R · 평균 +0.695R · 승률 33% · 낙폭 -4.0R · t 0.66 | 8회 · 합계 -1.2R · 평균 -0.148R · 승률 12% · 낙폭 -3.9R · t -0.22 |
| 12개월 | lcb | 5 | 52회 · 합계 +2.1R · 평균 +0.041R · 승률 23% · 낙폭 -12.2R · t 0.14 | 29회 · 합계 +1.2R · 평균 +0.040R · 승률 24% · 낙폭 -8.7R · t 0.10 | 23회 · 합계 +0.9R · 평균 +0.041R · 승률 22% · 낙폭 -7.4R · t 0.10 |
| 12개월 | lcb | 20 | 105회 · 합계 -3.6R · 평균 -0.034R · 승률 25% · 낙폭 -21.7R · t -0.19 | 51회 · 합계 -1.1R · 평균 -0.021R · 승률 25% · 낙폭 -14.4R · t -0.08 | 54회 · 합계 -2.5R · 평균 -0.046R · 승률 24% · 낙폭 -13.3R · t -0.19 |

별도 줄 — 다양성 선택(6개월·lcb·진입 다른 5개): oos 141회 · 합계 -5.6R · 평균 -0.040R · 승률 25% · 낙폭 -30.7R · t -0.19 · 앞 48회 · 합계 -5.5R · 평균 -0.115R · 승률 27% · 낙폭 -17.6R · t -0.43 · 뒤 93회 · 합계 -0.1R · 평균 -0.001R · 승률 24% · 낙폭 -22.4R · t -0.00

선택 규칙 18가지를 다 보여 준다(이것도 고르면 착시). 미리 정한 대표값 = **6개월 · lcb · 5개**.

### 대표 워크포워드(6개월·lcb·5개)가 달마다 고른 조합

- 2025-04: NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_TRAIL / NOISE|MKT|FIX1.5|atr_lo|regime50|PYR_TRAIL / VOL_SURGE|MKT|BAR|gap>=1%|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / NOISE|MKT|FIX1.5|atr_lo|both|PYR_TRAIL
- 2025-05: NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / ORB30|LIM_VWAP|BAR3|atr_lo|both|PYR_TRAIL / ORB30|LIM_VWAP|BAR3|atr_lo|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_EOD
- 2025-06: NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / VOL_SURGE|MKT|BAR|gap_in_range|both|PYR_EOD / VOL_SURGE|MKT|BAR|gap_in_range|regime50|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_TRAIL
- 2025-07: MOM60|LIM-0.1%|FIX1.5|prev_nr7|regime50|PYR_TRAIL / MOM60|MKT|FIX1.5|prev_nr7|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / HOD|MKT|BAR|rvol30>=1.3|regime50|EOD
- 2025-08: MOM60|LIM-0.1%|FIX1.5|prev_nr7|regime50|PYR_TRAIL / MOM60|MKT|FIX1.5|prev_nr7|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|LIM-0.1%|FIX2.5|rvol30>=1.3|regime50|PYR_EOD
- 2025-09: GAPGO|LIM-0.1%|BAR|prev_down|regime50|T30 / GAPGO|LIM-0.1%|FIX1.5|ret5_cold|regime50|TP5_EOD / GAPGO|MKT|FIX1.5|ret5_cold|regime50|TP5_EOD / NOISE|LIM-0.1%|FIX2.5|vix9_fear|both|PYR_EOD / NOISE|LIM-0.1%|FIX2.5|dow_tue_thu|regime50|PYR_EOD
- 2025-10: NOISE|LIM-0.1%|FIX2.5|vix9_fear|both|PYR_EOD / NOISE|MKT|FIX2.5|vix9_fear|both|PYR_EOD / NOISE|LIM-0.1%|FIX2.5|rvol30>=1.3|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX2.5|rvol30>=1.3|both|PYR_EOD
- 2025-11: VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|TP5_EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|HALF2_BE / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|TP2_120 / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD
- 2025-12: VWAP_RECLAIM|MKT|BAR|prev_nr7|both|PYR_EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD / PB2_ALLDAY|MKT|BAR|atr_lo|both|T90 / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD
- 2026-01: VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD / PB2_ALLDAY|LIM-0.1%|FIX1.5|atr_lo|both|EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD / PB2_ALLDAY|LIM_VWAP|BAR|ret5_cold|both|T30
- 2026-02: NOISE|LIM_VWAP|BAR|not_earn_react|both|TP2_120 / NOISE|LIM_VWAP|BAR|all|both|TP2_120 / NOISE|LIM_VWAP|BAR|gap>=1%|both|TP2_120 / NOISE|LIM_VWAP|BAR|move30>=1.5%|both|TP2_120 / OR15_FAIL|LIM-0.1%|BAR|prev_nr7|both|PYR_EOD
- 2026-03: PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|FIX1.5|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|TP5_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|TP5_EOD
- 2026-04: PB2|LIM-0.1%|FIX1.5|ret5_cold|regime50|PYR_EOD / D001|LIM-0.1%|BAR3|ret5_cold|regime50|PYR_EOD / D001|LIM-0.1%|BAR2|ret5_cold|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD
- 2026-05: D001|LIM_VWAP|BAR|rvol30<1|both|PYR_EOD / PB2|LIM-0.1%|BAR2|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR3|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD
- 2026-06: PB2|LIM-0.1%|FIX1.5|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2_ALLDAY|MKT|FIX1.5|ret5_cold|regime50|PYR_EOD / PB2_ALLDAY|MKT|BAR3|ret5_cold|regime50|PYR_EOD
- 2026-07: MOM60|LIM_VWAP|FIX1.5|gap_out_range|regime50|PYR_EOD / MOM60|LIM_VWAP|FIX1.5|gap_out_range|regime50|EOD / MOM60|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD / PB2|LIM-0.1%|BAR3|prev_down|regime50|PYR_TRAIL / PB2|LIM-0.1%|BAR2|prev_down|regime50|PYR_TRAIL
- 2026-08: PB2|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR2|prev_down|regime50|PYR_TRAIL / PB2|LIM-0.1%|BAR3|prev_down|regime50|PYR_TRAIL / D001|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL
- 2026-09: MOM60|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD / D001|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / D001|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR3|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|gap_in_range|regime50|PYR_EOD

## 표본 안 상위 30 (전 기간 합계, 매매 ≥ 100) — 5만 개 중 1등이라 대부분 운. 참고만

| 조합 (진입|체결|손절|필터|방향|청산) | 전체 | 2024-10~25-03 | 앞 | 뒤 |
|---|---|---|---|---|
| HOD|LIM-0.1%|BAR|vix_hi|both|PYR_EOD | 118회 · 합계 +79.8R · 평균 +0.676R · 승률 19% · 낙폭 -20.5R · t 1.31 | +5.5R | -17.1R | +91.3R |
| FIRST5_DIR|LIM-0.1%|FIX1.5|gap_in_range|both|PYR_EOD | 185회 · 합계 +76.4R · 평균 +0.413R · 승률 22% · 낙폭 -27.8R · t 1.35 | +1.6R | -1.6R | +76.4R |
| FIRST5_DIR|LIM-0.1%|BAR3|gap_in_range|both|PYR_EOD | 175회 · 합계 +70.8R · 평균 +0.404R · 승률 24% · 낙폭 -26.5R · t 1.50 | +5.8R | -10.4R | +75.3R |
| FIRST5_DIR|LIM-0.1%|FIX1.5|prev_down|both|PYR_EOD | 167회 · 합계 +69.2R · 평균 +0.414R · 승률 23% · 낙폭 -40.1R · t 1.39 | +4.3R | -31.1R | +96.0R |
| NOISE|MKT|FIX1.5|gap_in_range|both|PYR_EOD | 121회 · 합계 +68.4R · 평균 +0.566R · 승률 28% · 낙폭 -16.3R · t 1.51 | +25.2R | +25.9R | +17.3R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|T60 | 167회 · 합계 +64.6R · 평균 +0.387R · 승률 38% · 낙폭 -22.5R · t 2.05 | -2.1R | -11.2R | +77.9R |
| FIRST5_DIR|MKT|FIX1.5|all|both|PYR_EOD | 393회 · 합계 +63.0R · 평균 +0.160R · 승률 22% · 낙폭 -34.7R · t 0.93 | -8.8R | -6.2R | +78.1R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|T60 | 167회 · 합계 +62.9R · 평균 +0.377R · 승률 39% · 낙폭 -22.6R · t 2.01 | -4.3R | -11.4R | +78.6R |
| FIRST5_DIR|MKT|FIX1.5|gap_in_range|both|PYR_EOD | 203회 · 합계 +62.5R · 평균 +0.308R · 승률 21% · 낙폭 -24.0R · t 1.11 | +3.1R | +4.0R | +55.4R |
| FIRST5_DIR|MKT|FIX1.5|rvol30<1|both|PYR_EOD | 229회 · 합계 +61.8R · 평균 +0.270R · 승률 25% · 낙폭 -20.7R · t 1.23 | +12.7R | -12.7R | +61.8R |
| NOISE|LIM-0.1%|FIX1.5|gap_in_range|both|PYR_EOD | 113회 · 합계 +59.0R · 평균 +0.522R · 승률 28% · 낙폭 -14.9R · t 1.42 | +26.8R | +29.7R | +2.5R |
| FIRST5_DIR|LIM-0.1%|BAR2|gap_in_range|both|PYR_EOD | 171회 · 합계 +58.9R · 평균 +0.344R · 승률 23% · 낙폭 -26.5R · t 1.29 | +5.8R | -10.4R | +63.4R |
| HOD|LIM-0.1%|BAR|vix_hi|both|T90 | 118회 · 합계 +58.4R · 평균 +0.495R · 승률 41% · 낙폭 -6.7R · t 2.16 | +13.1R | +10.3R | +35.0R |
| HOD|MKT|BAR|vix_hi|both|PYR_EOD | 127회 · 합계 +57.4R · 평균 +0.452R · 승률 20% · 낙폭 -28.7R · t 1.05 | -0.5R | -19.6R | +77.6R |
| OR15_FAIL|MKT|FIX1.5|dow_ex_mon_fri|both|PYR_EOD | 197회 · 합계 +56.3R · 평균 +0.286R · 승률 27% · 낙폭 -33.8R · t 1.15 | +3.8R | +29.1R | +23.4R |
| OR15_FAIL|MKT|FIX1.5|dow_tue_thu|both|PYR_EOD | 197회 · 합계 +56.3R · 평균 +0.286R · 승률 27% · 낙폭 -33.8R · t 1.15 | +3.8R | +29.1R | +23.4R |
| FIRST5_DIR|MKT|BAR3|gap_in_range|both|PYR_EOD | 192회 · 합계 +56.2R · 평균 +0.293R · 승률 23% · 낙폭 -20.7R · t 1.22 | +7.7R | -5.4R | +53.9R |
| OR15_FAIL|LIM_VWAP|FIX1.5|dow_ex_mon_fri|both|EOD | 185회 · 합계 +55.3R · 평균 +0.299R · 승률 41% · 낙폭 -8.8R · t 1.88 | -4.2R | +18.3R | +41.2R |
| OR15_FAIL|LIM_VWAP|FIX1.5|dow_tue_thu|both|EOD | 185회 · 합계 +55.3R · 평균 +0.299R · 승률 41% · 낙폭 -8.8R · t 1.88 | -4.2R | +18.3R | +41.2R |
| MOM60|MKT|FIX1.5|atr_lo|both|PYR_EOD | 114회 · 합계 +55.3R · 평균 +0.485R · 승률 27% · 낙폭 -18.7R · t 1.55 | +35.9R | +10.0R | +9.4R |
| FIRST5_DIR|LIM-0.1%|FIX2.5|prev_down|both|PYR_EOD | 167회 · 합계 +55.1R · 평균 +0.330R · 승률 31% · 낙폭 -25.2R · t 1.73 | +0.5R | -17.7R | +72.3R |
| FIRST5_DIR|LIM-0.1%|BAR3|prev_down|both|PYR_EOD | 156회 · 합계 +54.9R · 평균 +0.352R · 승률 25% · 낙폭 -33.9R · t 1.31 | +7.1R | -27.7R | +75.6R |
| MOM60|LIM-0.1%|FIX1.5|atr_lo|both|PYR_EOD | 107회 · 합계 +54.8R · 평균 +0.512R · 승률 25% · 낙폭 -17.1R · t 1.53 | +34.5R | +8.2R | +12.0R |
| MOM60|MKT|FIX1.5|vix_calm|both|PYR_EOD | 172회 · 합계 +53.7R · 평균 +0.312R · 승률 28% · 낙폭 -17.6R · t 1.39 | +20.3R | +12.2R | +21.2R |
| HOD|LIM-0.1%|BAR|vix_hi|both|TRAIL_VWAP | 118회 · 합계 +53.6R · 평균 +0.454R · 승률 27% · 낙폭 -12.0R · t 1.42 | +3.2R | +3.0R | +47.4R |
| FIRST5_DIR|LIM-0.1%|FIX2.5|gap_in_range|both|PYR_EOD | 185회 · 합계 +53.6R · 평균 +0.290R · 승률 28% · 낙폭 -22.0R · t 1.50 | +1.7R | -6.7R | +58.6R |
| FIRST5_DIR|LIM-0.1%|FIX1.5|all|both|PYR_EOD | 362회 · 합계 +53.3R · 평균 +0.147R · 승률 22% · 낙폭 -39.2R · t 0.81 | -12.1R | -14.9R | +80.4R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|T90 | 167회 · 합계 +53.0R · 평균 +0.317R · 승률 35% · 낙폭 -26.8R · t 1.57 | -5.2R | -9.8R | +67.9R |
| FIRST5_DIR|MKT|FIX1.5|not_earn_react|both|PYR_EOD | 373회 · 합계 +52.9R · 평균 +0.142R · 승률 22% · 낙폭 -32.6R · t 0.81 | -6.6R | -1.3R | +60.9R |
| MOM60|LIM-0.1%|FIX1.5|vix_calm|both|PYR_EOD | 158회 · 합계 +52.9R · 평균 +0.335R · 승률 25% · 낙폭 -19.6R · t 1.34 | +18.5R | +7.3R | +27.1R |

## 부품별 평균 기여 (그 부품을 가진 모든 조합의 매매당 평균 R, 전 기간)

- **진입**: PB2 +0.115 · D001 +0.070 · PB2_ALLDAY +0.067 · NOISE +0.061 · MOM60 +0.046 · HOD -0.009 · FIRST5_DIR -0.015 · OR15_FAIL -0.029 · ORB30 -0.034 · RSI_PB -0.047 · VWAP_RECLAIM -0.051 · EMA_PB -0.061 · DRIVE_PB -0.067 · VWAP2SD_FADE -0.074 · GAPGO -0.085 · VOL_SURGE -0.112
- **체결**: LIM_VWAP -0.013 · MKT -0.021 · LIM-0.1% -0.022
- **손절**: ATR0.4 +0.012 · FIX2.5 +0.005 · FIX1.5 -0.012 · BAR3 -0.014 · BAR2 -0.014 · BAR -0.088
- **날 필터**: earn_react +0.124 · ib30_wide +0.067 · rvol30>=1.3 +0.031 · move30>=1.5% +0.007 · ret5_cold -0.001 · rvol30<1 -0.014 · vix_calm -0.014 · dow_tue_thu -0.014 · dow_ex_mon_fri -0.014 · vix9_fear -0.016 · atr_lo -0.018 · gap_out_range -0.021 · prev_down -0.025 · gap>=1% -0.026 · ret5_hot -0.027 · all -0.027 · prev_up -0.029 · atr_hi -0.033 · gap_in_range -0.034 · not_earn_react -0.035 · gap<1% -0.036 · vix_hi -0.046 · prev_nr7 -0.060
- **방향**: regime50 +0.015 · both -0.021 · long -0.050
- **청산**: T90 +0.006 · T60 +0.003 · TP3_120 +0.001 · TP2_120 -0.004 · TP5_EOD -0.011 · BE3 -0.014 · TRAIL_ATR -0.015 · T30 -0.021 · EOD -0.022 · HALF2_BE -0.023 · TRAIL_VWAP -0.031 · PYR_TRAIL -0.047 · PYR_EOD -0.078


---
# 탐색 엔진 v4 전진 시험 (새 날짜 2026-09-23~, 8거래일)

- 엔진 대표(6개월·lcb·5개): 1회 · 합계 -1.1R · 평균 -1.053R · 승률 0% · 낙폭 -1.1R · t nan
- ② (엔진 기준선, 0.08%): 1회 · 합계 -1.1R · 평균 -1.053R · 승률 0% · 낙폭 -1.1R · t nan

## 날짜별

| 날짜 | 엔진 R | ② R |
|---|---|---|
| 2026-09-23 |  | -1.05 |
| 2026-09-24 | -1.05 |  |
| 2026-09-25 |  |  |
| 2026-09-28 |  |  |
| 2026-09-29 |  |  |
| 2026-09-30 |  |  |
| 2026-10-01 |  |  |
| 2026-10-02 |  |  |

## 이번 달·지난달 엔진이 쓰는 조합

- 2026-09: MOM60|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD / D001|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / D001|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR3|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|gap_in_range|regime50|PYR_EOD
- 2026-10: D001|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / D001|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / DRIVE_PB|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD
