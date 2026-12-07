# 탐색 엔진 v2 — 세션 요약 (2026-10-05 09:52 KST)

## 사용자가 결정할 것
없음. 통과 없음. (`research/search/search_report.md` 는 아직 없음 — 사용자 PC 무작위 탐색 결과가 push 되지 않았다. 이번 세션엔 옮길 것이 없다.)

## 대표 워크포워드(6개월·lcb·5개) vs ②
**v2 대표 oos 88회 · +30.5R · 평균 +0.347R · 낙폭 −14.9R** vs ② oos 124회 · +29.8R → 합계는 근소 우위지만 **매매 88<110, 낙폭 −14.9<−10R → 불통과**. (v1: 73회 +8.8R.) 앞 구간 −2.0R · 뒤 +32.6R (고지만).
- 다양성 선택(별도 줄, 진입이 다른 5개): 133회 +11.2R 낙폭 −23.1R → 대표보다 나쁨.
- 이번 추가 부품(v2): 날 필터 8개(화~목·월금 제외·전날 상승/하락·갭 범위 안/밖·5일 ±5%), 청산 T30·T90, 선택기 '다양성'(별도 줄만). 조합 77,220→164,268. ② 재현 124회 +29.8R 유지 확인.
- 대표 선택 규칙은 바꾸지 않았다. 일부 새 필터(prev_down·gap_in/out)가 최근 달에 뽑혔다 — 표본이 작으니 착시 가능.

## 전진 시험 (새 날짜 2026-09-23~10-02, 8거래일)
- 엔진 v1 대표: 0회. ② 1회 −1.1R.
- 트랙 H: ② 1회 −1.05R · h121 1회 −0.02R · h113 0회 · h118 4회 평균 −0.56R 합계 −2.2R · h101 0회 (15거래일 미만, 판정 보류).

---
# 탐색 엔진 v2 보고서

조합 164,268개 · 날짜 2024-12-13 ~ 2026-09-22 (443일) · 비용 왕복 0.08% · 지정가는 닿아야 체결 · 하루 1회 · 15:55 청산

## 기준선 (엔진 안의 ② 근사)
- PB2|MKT|BAR2|all|both|TP3_120: 전체 150회 · 합계 +23.7R · 평균 +0.158R · 승률 47% · 낙폭 -10.6R · t 1.59
  - oos 124회 · 합계 +29.8R · 평균 +0.240R · 승률 49% · 낙폭 -5.8R · t 2.16 · 앞 37회 · 합계 +0.0R · 평균 +0.001R · 승률 35% · 낙폭 -5.8R · t 0.00 · 뒤 87회 · 합계 +29.8R · 평균 +0.342R · 승률 55% · 낙폭 -4.7R · t 2.52

## 워크포워드 — 매달 직전 성적만 보고 고른 조합의 다음 달 성적 (표본 밖)

| 학습 창 | 점수 | 고르는 수 | oos 전체 | 앞 2025-04~09 | 뒤 2025-10~ |
|---|---|---|---|---|---|
| 3개월 | sum | 1 | 132회 · 합계 -42.2R · 평균 -0.319R · 승률 17% · 낙폭 -49.3R · t -1.93 | 44회 · 합계 -13.3R · 평균 -0.302R · 승률 18% · 낙폭 -18.0R · t -1.05 | 88회 · 합계 -28.9R · 평균 -0.328R · 승률 17% · 낙폭 -31.3R · t -1.61 |
| 3개월 | sum | 5 | 224회 · 합계 +4.0R · 평균 +0.018R · 승률 22% · 낙폭 -41.5R · t 0.09 | 63회 · 합계 +5.6R · 평균 +0.089R · 승률 29% · 낙폭 -12.7R · t 0.33 | 161회 · 합계 -1.6R · 평균 -0.010R · 승률 20% · 낙폭 -41.5R · t -0.04 |
| 3개월 | sum | 20 | 298회 · 합계 +25.8R · 평균 +0.087R · 승률 28% · 낙폭 -34.1R · t 0.54 | 98회 · 합계 +11.3R · 평균 +0.115R · 승률 33% · 낙폭 -13.8R · t 0.58 | 200회 · 합계 +14.5R · 평균 +0.073R · 승률 25% · 낙폭 -34.1R · t 0.33 |
| 3개월 | lcb | 1 | 53회 · 합계 +4.2R · 평균 +0.079R · 승률 25% · 낙폭 -14.4R · t 0.21 | 8회 · 합계 -4.5R · 평균 -0.564R · 승률 12% · 낙폭 -4.5R · t -3.45 | 45회 · 합계 +8.7R · 평균 +0.194R · 승률 27% · 낙폭 -14.4R · t 0.43 |
| 3개월 | lcb | 5 | 108회 · 합계 +29.8R · 평균 +0.276R · 승률 30% · 낙폭 -13.3R · t 1.03 | 36회 · 합계 +4.0R · 평균 +0.111R · 승률 31% · 낙폭 -6.6R · t 0.36 | 72회 · 합계 +25.8R · 평균 +0.359R · 승률 29% · 낙폭 -13.3R · t 0.96 |
| 3개월 | lcb | 20 | 179회 · 합계 +22.2R · 평균 +0.124R · 승률 30% · 낙폭 -21.7R · t 0.78 | 63회 · 합계 +9.3R · 평균 +0.147R · 승률 30% · 낙폭 -8.7R · t 0.63 | 116회 · 합계 +13.0R · 평균 +0.112R · 승률 30% · 낙폭 -21.7R · t 0.53 |
| 6개월 | sum | 1 | 130회 · 합계 -7.7R · 평균 -0.059R · 승률 20% · 낙폭 -53.0R · t -0.19 | 40회 · 합계 +2.7R · 평균 +0.067R · 승률 25% · 낙폭 -10.2R · t 0.20 | 90회 · 합계 -10.4R · 평균 -0.115R · 승률 18% · 낙폭 -53.0R · t -0.27 |
| 6개월 | sum | 5 | 194회 · 합계 -7.2R · 평균 -0.037R · 승률 22% · 낙폭 -53.3R · t -0.17 | 51회 · 합계 +1.5R · 평균 +0.028R · 승률 25% · 낙폭 -10.9R · t 0.10 | 143회 · 합계 -8.7R · 평균 -0.061R · 승률 21% · 낙폭 -53.3R · t -0.21 |
| 6개월 | sum | 20 | 260회 · 합계 -12.7R · 평균 -0.049R · 승률 27% · 낙폭 -41.2R · t -0.32 | 74회 · 합계 +11.5R · 평균 +0.156R · 승률 31% · 낙폭 -12.1R · t 0.60 | 186회 · 합계 -24.3R · 평균 -0.130R · 승률 25% · 낙폭 -41.2R · t -0.71 |
| 6개월 | lcb | 1 | 43회 · 합계 +23.6R · 평균 +0.548R · 승률 28% · 낙폭 -13.1R · t 0.96 | 9회 · 합계 +6.2R · 평균 +0.694R · 승률 33% · 낙폭 -4.0R · t 0.66 | 34회 · 합계 +17.3R · 평균 +0.510R · 승률 26% · 낙폭 -13.1R · t 0.76 |
| 6개월 | lcb | 5 | 88회 · 합계 +30.5R · 평균 +0.347R · 승률 30% · 낙폭 -14.9R · t 1.11 | 28회 · 합계 -2.0R · 평균 -0.072R · 승률 21% · 낙폭 -11.9R · t -0.18 | 60회 · 합계 +32.6R · 평균 +0.543R · 승률 33% · 낙폭 -6.7R · t 1.30 |
| 6개월 | lcb | 20 | 144회 · 합계 +46.5R · 평균 +0.323R · 승률 33% · 낙폭 -14.8R · t 1.36 | 57회 · 합계 -4.0R · 평균 -0.070R · 승률 23% · 낙폭 -14.8R · t -0.29 | 87회 · 합계 +50.4R · 평균 +0.580R · 승률 39% · 낙폭 -11.5R · t 1.62 |
| 12개월 | sum | 1 | 138회 · 합계 -21.7R · 평균 -0.157R · 승률 20% · 낙폭 -39.6R · t -0.59 | 48회 · 합계 -0.1R · 평균 -0.001R · 승률 25% · 낙폭 -10.2R · t -0.00 | 90회 · 합계 -21.6R · 평균 -0.240R · 승률 18% · 낙폭 -38.7R · t -0.63 |
| 12개월 | sum | 5 | 217회 · 합계 +12.9R · 평균 +0.059R · 승률 25% · 낙폭 -34.3R · t 0.29 | 57회 · 합계 +0.6R · 평균 +0.010R · 승률 26% · 낙폭 -11.3R · t 0.04 | 160회 · 합계 +12.3R · 평균 +0.077R · 승률 25% · 낙폭 -34.3R · t 0.29 |
| 12개월 | sum | 20 | 269회 · 합계 -11.5R · 평균 -0.043R · 승률 25% · 낙폭 -58.8R · t -0.33 | 67회 · 합계 +12.5R · 평균 +0.186R · 승률 27% · 낙폭 -11.2R · t 0.65 | 202회 · 합계 -24.0R · 평균 -0.119R · 승률 25% · 낙폭 -58.8R · t -0.83 |
| 12개월 | lcb | 1 | 24회 · 합계 +5.0R · 평균 +0.207R · 승률 25% · 낙폭 -7.6R · t 0.40 | 9회 · 합계 +6.2R · 평균 +0.694R · 승률 33% · 낙폭 -4.0R · t 0.66 | 15회 · 합계 -1.3R · 평균 -0.085R · 승률 20% · 낙폭 -6.1R · t -0.15 |
| 12개월 | lcb | 5 | 53회 · 합계 +3.2R · 평균 +0.059R · 승률 26% · 낙폭 -11.2R · t 0.21 | 28회 · 합계 +0.5R · 평균 +0.017R · 승률 25% · 낙폭 -11.0R · t 0.04 | 25회 · 합계 +2.7R · 평균 +0.107R · 승률 28% · 낙폭 -8.3R · t 0.25 |
| 12개월 | lcb | 20 | 112회 · 합계 -0.6R · 평균 -0.006R · 승률 29% · 낙폭 -21.8R · t -0.03 | 52회 · 합계 -4.6R · 평균 -0.089R · 승률 25% · 낙폭 -16.2R · t -0.36 | 60회 · 합계 +4.0R · 평균 +0.067R · 승률 32% · 낙폭 -9.4R · t 0.29 |

별도 줄 — 다양성 선택(6개월·lcb·진입 다른 5개): oos 133회 · 합계 +11.2R · 평균 +0.084R · 승률 30% · 낙폭 -23.1R · t 0.39 · 앞 44회 · 합계 -8.2R · 평균 -0.186R · 승률 23% · 낙폭 -19.5R · t -0.70 · 뒤 89회 · 합계 +19.4R · 평균 +0.218R · 승률 34% · 낙폭 -18.0R · t 0.74

선택 규칙 18가지를 다 보여 준다(이것도 고르면 착시). 미리 정한 대표값 = **6개월 · lcb · 5개**.

### 대표 워크포워드(6개월·lcb·5개)가 달마다 고른 조합

- 2025-04: NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_TRAIL / NOISE|MKT|FIX1.5|atr_lo|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / NOISE|MKT|FIX1.5|atr_lo|both|PYR_TRAIL / ORB30|LIM_VWAP|FIX1.5|gap_out_range|both|PYR_TRAIL
- 2025-05: NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / ORB30|LIM_VWAP|BAR3|atr_lo|both|PYR_TRAIL / ORB30|LIM_VWAP|BAR3|atr_lo|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_EOD
- 2025-06: NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|atr_lo|regime50|PYR_EOD / HOD|MKT|BAR|rvol30>=1.3|regime50|EOD
- 2025-07: MOM60|LIM-0.1%|FIX1.5|prev_nr7|regime50|PYR_TRAIL / MOM60|MKT|FIX1.5|prev_nr7|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / HOD|MKT|BAR|rvol30>=1.3|regime50|EOD
- 2025-08: MOM60|LIM-0.1%|FIX1.5|prev_nr7|regime50|PYR_TRAIL / MOM60|MKT|FIX1.5|prev_nr7|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|LIM-0.1%|FIX2.5|rvol30>=1.3|regime50|PYR_EOD
- 2025-09: GAPGO|LIM-0.1%|BAR|prev_down|regime50|T30 / GAPGO|LIM-0.1%|FIX1.5|ret5_cold|regime50|TP5_EOD / GAPGO|MKT|FIX1.5|ret5_cold|regime50|TP5_EOD / NOISE|LIM-0.1%|FIX2.5|dow_tue_thu|regime50|PYR_EOD / NOISE|LIM-0.1%|FIX2.5|dow_ex_mon_fri|regime50|PYR_EOD
- 2025-10: NOISE|LIM-0.1%|FIX2.5|rvol30>=1.3|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX2.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / GAPGO|LIM-0.1%|BAR|prev_down|regime50|T30
- 2025-11: VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|TP5_EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|HALF2_BE / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|TP2_120 / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD
- 2025-12: VWAP_RECLAIM|MKT|BAR|prev_nr7|both|PYR_EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD / PB2_ALLDAY|MKT|BAR|atr_lo|both|T90 / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD
- 2026-01: VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|TP5_EOD / PB2_ALLDAY|LIM-0.1%|FIX1.5|atr_lo|both|EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD / PB2_ALLDAY|LIM_VWAP|BAR|ret5_cold|both|T30
- 2026-02: NOISE|LIM_VWAP|BAR|all|both|TP2_120 / NOISE|LIM_VWAP|BAR|gap>=1%|both|TP2_120 / NOISE|LIM_VWAP|BAR|move30>=1.5%|both|TP2_120 / HOD|MKT|BAR|gap_in_range|long|PYR_EOD / PB2_ALLDAY|LIM_VWAP|BAR|ret5_cold|both|T30
- 2026-03: PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|FIX1.5|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|TP5_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|TP5_EOD
- 2026-04: PB2|LIM-0.1%|FIX1.5|ret5_cold|regime50|PYR_EOD / D001|LIM-0.1%|BAR2|ret5_cold|regime50|PYR_EOD / D001|LIM-0.1%|BAR3|ret5_cold|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD
- 2026-05: D001|LIM_VWAP|BAR|rvol30<1|both|PYR_EOD / PB2|LIM-0.1%|BAR2|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR3|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD
- 2026-06: PB2|LIM-0.1%|FIX1.5|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2_ALLDAY|MKT|FIX1.5|ret5_cold|regime50|PYR_EOD / PB2_ALLDAY|MKT|BAR2|ret5_cold|regime50|PYR_EOD
- 2026-07: MOM60|LIM_VWAP|FIX1.5|gap_out_range|regime50|PYR_EOD / MOM60|LIM_VWAP|FIX1.5|gap_out_range|regime50|EOD / MOM60|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD / PB2|LIM-0.1%|BAR3|prev_down|regime50|PYR_TRAIL / PB2|LIM-0.1%|BAR2|prev_down|regime50|PYR_TRAIL
- 2026-08: PB2|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR3|prev_down|regime50|PYR_TRAIL / PB2|LIM-0.1%|BAR2|prev_down|regime50|PYR_TRAIL / D001|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL
- 2026-09: MOM60|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD / D001|LIM-0.1%|BAR3|ib30_wide|long|PYR_TRAIL / D001|LIM-0.1%|BAR2|ib30_wide|long|PYR_TRAIL / PB2|LIM-0.1%|BAR3|gap_in_range|regime50|PYR_EOD / PB2|LIM-0.1%|BAR2|gap_in_range|regime50|PYR_EOD

## 표본 안 상위 30 (전 기간 합계, 매매 ≥ 100) — 5만 개 중 1등이라 대부분 운. 참고만

| 조합 (진입|체결|손절|필터|방향|청산) | 전체 | 2024-10~25-03 | 앞 | 뒤 |
|---|---|---|---|---|
| NOISE|MKT|FIX1.5|gap_in_range|both|PYR_EOD | 121회 · 합계 +68.4R · 평균 +0.566R · 승률 28% · 낙폭 -16.3R · t 1.51 | +25.2R | +25.9R | +17.3R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|T60 | 167회 · 합계 +64.6R · 평균 +0.387R · 승률 38% · 낙폭 -22.5R · t 2.05 | -2.1R | -11.2R | +77.9R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|T60 | 167회 · 합계 +62.9R · 평균 +0.377R · 승률 39% · 낙폭 -22.6R · t 2.01 | -4.3R | -11.4R | +78.6R |
| NOISE|LIM-0.1%|FIX1.5|gap_in_range|both|PYR_EOD | 113회 · 합계 +59.0R · 평균 +0.522R · 승률 28% · 낙폭 -14.9R · t 1.42 | +26.8R | +29.7R | +2.5R |
| MOM60|MKT|FIX1.5|atr_lo|both|PYR_EOD | 114회 · 합계 +55.3R · 평균 +0.485R · 승률 27% · 낙폭 -18.7R · t 1.55 | +35.9R | +10.0R | +9.4R |
| MOM60|LIM-0.1%|FIX1.5|atr_lo|both|PYR_EOD | 107회 · 합계 +54.8R · 평균 +0.512R · 승률 25% · 낙폭 -17.1R · t 1.53 | +34.5R | +8.2R | +12.0R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|T90 | 167회 · 합계 +53.0R · 평균 +0.317R · 승률 35% · 낙폭 -26.8R · t 1.57 | -5.2R | -9.8R | +67.9R |
| MOM60|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL | 107회 · 합계 +51.1R · 평균 +0.477R · 승률 38% · 낙폭 -14.8R · t 1.78 | +40.3R | +11.5R | -0.7R |
| MOM60|MKT|FIX1.5|atr_lo|both|PYR_TRAIL | 114회 · 합계 +50.7R · 평균 +0.445R · 승률 37% · 낙폭 -16.1R · t 1.77 | +41.4R | +14.1R | -4.8R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|TRAIL_ATR | 167회 · 합계 +49.2R · 평균 +0.295R · 승률 34% · 낙폭 -23.0R · t 1.60 | -4.2R | -5.6R | +59.1R |
| NOISE|MKT|FIX1.5|prev_down|both|PYR_EOD | 103회 · 합계 +48.8R · 평균 +0.474R · 승률 23% · 낙폭 -17.9R · t 1.15 | +16.9R | +18.5R | +13.4R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|T90 | 167회 · 합계 +47.9R · 평균 +0.287R · 승률 35% · 낙폭 -28.7R · t 1.44 | -7.9R | -11.6R | +67.5R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|PYR_TRAIL | 167회 · 합계 +47.9R · 평균 +0.287R · 승률 22% · 낙폭 -38.2R · t 0.94 | -13.0R | -8.7R | +69.6R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|TRAIL_ATR | 167회 · 합계 +47.6R · 평균 +0.285R · 승률 34% · 낙폭 -24.3R · t 1.55 | -4.5R | -6.7R | +58.7R |
| NOISE|MKT|FIX2.5|gap_in_range|both|PYR_EOD | 121회 · 합계 +47.5R · 평균 +0.392R · 승률 35% · 낙폭 -9.5R · t 1.65 | +11.8R | +20.3R | +15.4R |
| VWAP2SD_FADE|MKT|BAR|prev_down|both|PYR_TRAIL | 167회 · 합계 +46.8R · 평균 +0.280R · 승률 22% · 낙폭 -38.9R · t 0.92 | -12.5R | -10.0R | +69.3R |
| D001|LIM-0.1%|BAR2|gap>=1%|both|T60 | 181회 · 합계 +45.8R · 평균 +0.253R · 승률 51% · 낙폭 -9.9R · t 2.50 | -3.9R | -2.0R | +51.7R |
| D001|LIM-0.1%|FIX1.5|gap>=1%|both|T60 | 188회 · 합계 +45.5R · 평균 +0.242R · 승률 50% · 낙폭 -9.0R · t 2.34 | -2.9R | -1.9R | +50.4R |
| VWAP2SD_FADE|MKT|BAR|move30>=1.5%|both|T60 | 188회 · 합계 +44.9R · 평균 +0.239R · 승률 36% · 낙폭 -18.0R · t 1.42 | -8.8R | +6.5R | +47.2R |
| VWAP2SD_FADE|LIM_VWAP|BAR|prev_down|both|T30 | 167회 · 합계 +44.9R · 평균 +0.269R · 승률 42% · 낙폭 -15.2R · t 1.64 | +0.3R | -4.0R | +48.6R |
| D001|LIM-0.1%|BAR3|gap>=1%|both|T60 | 183회 · 합계 +44.9R · 평균 +0.245R · 승률 51% · 낙폭 -9.8R · t 2.45 | -3.9R | -2.0R | +50.8R |
| VWAP_RECLAIM|LIM_VWAP|BAR2|gap>=1%|both|EOD | 303회 · 합계 +44.7R · 평균 +0.148R · 승률 37% · 낙폭 -17.5R · t 1.25 | -3.7R | +13.1R | +35.4R |
| VWAP_RECLAIM|LIM_VWAP|FIX1.5|gap>=1%|both|EOD | 306회 · 합계 +44.6R · 평균 +0.146R · 승률 36% · 낙폭 -17.2R · t 1.19 | -3.7R | +14.5R | +33.8R |
| VWAP2SD_FADE|LIM_VWAP|BAR|move30>=1.5%|both|T60 | 188회 · 합계 +44.5R · 평균 +0.236R · 승률 36% · 낙폭 -19.0R · t 1.41 | -8.8R | +6.7R | +46.6R |
| VWAP_RECLAIM|LIM_VWAP|BAR2|gap_out_range|both|PYR_EOD | 182회 · 합계 +43.7R · 평균 +0.240R · 승률 27% · 낙폭 -19.9R · t 0.99 | -11.2R | +14.3R | +40.6R |
| NOISE|LIM-0.1%|FIX2.5|gap_in_range|both|PYR_EOD | 113회 · 합계 +43.5R · 평균 +0.385R · 승률 35% · 낙폭 -8.6R · t 1.63 | +13.5R | +23.6R | +6.4R |
| D001|MKT|BAR2|gap>=1%|both|T60 | 195회 · 합계 +43.4R · 평균 +0.222R · 승률 51% · 낙폭 -12.3R · t 2.37 | -6.4R | -2.5R | +52.3R |
| MOM60|MKT|FIX1.5|prev_up|both|EOD | 161회 · 합계 +42.9R · 평균 +0.267R · 승률 37% · 낙폭 -14.5R · t 1.64 | +28.5R | +10.8R | +3.7R |
| VWAP_RECLAIM|MKT|FIX1.5|dow_ex_mon_fri|both|PYR_EOD | 241회 · 합계 +42.9R · 평균 +0.178R · 승률 21% · 낙폭 -33.0R · t 0.80 | -4.2R | +17.9R | +29.3R |
| VWAP_RECLAIM|MKT|FIX1.5|dow_tue_thu|both|PYR_EOD | 241회 · 합계 +42.9R · 평균 +0.178R · 승률 21% · 낙폭 -33.0R · t 0.80 | -4.2R | +17.9R | +29.3R |

## 부품별 평균 기여 (그 부품을 가진 모든 조합의 매매당 평균 R, 전 기간)

- **진입**: PB2 +0.121 · D001 +0.076 · PB2_ALLDAY +0.073 · NOISE +0.064 · MOM60 +0.045 · HOD -0.006 · ORB30 -0.034 · RSI_PB -0.049 · VWAP_RECLAIM -0.050 · EMA_PB -0.056 · DRIVE_PB -0.065 · VWAP2SD_FADE -0.074 · GAPGO -0.088
- **체결**: LIM-0.1% -0.015 · MKT -0.015 · LIM_VWAP -0.016
- **손절**: ATR0.4 +0.015 · FIX2.5 +0.005 · BAR2 -0.009 · FIX1.5 -0.009 · BAR3 -0.011 · BAR -0.076
- **날 필터**: ib30_wide +0.085 · rvol30>=1.3 +0.029 · move30>=1.5% +0.015 · atr_lo -0.002 · rvol30<1 -0.007 · ret5_cold -0.007 · gap_out_range -0.014 · dow_tue_thu -0.017 · dow_ex_mon_fri -0.017 · gap>=1% -0.019 · prev_up -0.020 · ret5_hot -0.022 · all -0.025 · prev_down -0.032 · gap_in_range -0.036 · atr_hi -0.039 · prev_nr7 -0.043 · gap<1% -0.061
- **방향**: regime50 +0.016 · both -0.017 · long -0.042
- **청산**: T90 +0.012 · TP3_120 +0.010 · TP2_120 +0.006 · T60 +0.005 · TRAIL_ATR -0.007 · BE3 -0.010 · TP5_EOD -0.012 · T30 -0.014 · HALF2_BE -0.022 · EOD -0.025 · TRAIL_VWAP -0.027 · PYR_TRAIL -0.035 · PYR_EOD -0.080
