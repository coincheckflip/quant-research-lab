# 탐색 엔진 v17 — 새 진입 5개(이동평균·오실레이터·변동성·거래량·캔들 패턴)

## 사용자가 결정할 것
없음(통과 없음). 대표 워크포워드 oos 216회 **+0.9R**(낙폭 −39.4R) vs ② 124회 +29.8R → **불통과**. 같은 규칙이 v15 −23.4R → v16 −21.9R → v17 +0.9R 로 부품 5개가 들어올 때마다 ±20R 흔들린다 = 대표 선택 규칙이 불안정하다는 증거(새 부품 5개 모두 전 구간 평균 R < 0 인데 대표 성적만 바뀜). 선택 규칙을 더 보수적으로(후보 수 줄이기·최소 매매 상향) 바꾸는 것은 새 버전에서 결과 보기 전에 사전 등록해야 함 — 다음 세션 과제.

## 이번에 한 것
- 새 진입 5개(VWAP 계열 0): EMA_RIBBON_FLIP(이동평균, EMA5/10/20 정렬) · STOCHRSI_CROSS(오실레이터, 스토캐스틱 RSI) · BB20_WALK(변동성, 볼린저 밴드 타기 — BB20_REENTRY 의 반대 해석) · VOL_DRYUP_BREAK(거래량, 고갈 후 급증 — 79일에 9회로 희박) · ENGULF_AFTER_DROP(가격 행동, 3봉 하락 뒤 장악형 — 불코프스키).
- 신호 수(2026-06~09, 79일): 130 · 157 · 96 · 9 · 156. VOL_DRYUP 은 처음 정의(3봉 60%)가 0회라 성적을 보기 전 '2봉 70%' 로 완화.
- 부품 5개 모두 평균 R 마이너스(ENGULF −0.044 · BB20_WALK −0.053 · EMA_RIBBON −0.064 · STOCHRSI −0.098 · VOL_DRYUP −0.148). 대표에는 EMA_RIBBON_FLIP 이 6/18달 뽑혔고 뺀 대표는 −21.9R — 평균 −0.064R 인 부품이 선택 운으로 +22R 을 만든 착시 사례.
- 복리(1,500만, 1회 위험 2%): ② 2,619만(−11%) · v17 대표 1,248만(−56%) · v11 규칙 1,415만(−49%).

## 전진 시험 (2026-09-23~10-02, 8거래일)
v15·v16 과 같음(② 1회 −1.1R · h118 4회 −2.2R · h121 1회 −0.0R · h113·h101 0회 · 엔진 대표는 `engine_v17_forward.md`). 15거래일 전이라 판정 없음.

## 무작위 탐색
v15 와 같음(2026-10-06 03:10 KST 273만 개): 탐색 대표 164회 +33.4R 낙폭 −15.0R vs ② 124회 +29.8R 낙폭 −5.8R → 낙폭 기준 불통과. PC 탐색이 v15~v17 부품 15개를 자동 편입.

## 비교 줄
② 124회 +29.8R · v11 규칙 173회 +13.5R(낙폭 −31.4R) · v8 대표(보관함 SEL_v8) 약세 · 보관함 최근 3개월 1등 SEL_v12 +13.9R(oos 전체는 약함).


조합 1,485,432개 · 날짜 2024-12-13 ~ 2026-09-22 (443일) · 비용 왕복 0.08% · 지정가는 닿아야 체결 · 하루 1회 · 15:55 청산

## 기준선 (엔진 안의 ② 근사)
- PB2|MKT|BAR2|all|both|TP3_120: 전체 150회 · 합계 +23.7R · 평균 +0.158R · 승률 47% · 낙폭 -10.6R · t 1.59
  - oos 124회 · 합계 +29.8R · 평균 +0.240R · 승률 49% · 낙폭 -5.8R · t 2.16 · 앞 37회 · 합계 +0.0R · 평균 +0.001R · 승률 35% · 낙폭 -5.8R · t 0.00 · 뒤 87회 · 합계 +29.8R · 평균 +0.342R · 승률 55% · 낙폭 -4.7R · t 2.52

## 부품별 성적표 (진입 부품 × 같은 중립 조합, 0.08%)

oos = 2025-04~2026-09 · 앞/뒤/전 = 구간별 합계 · ★ = 이번 버전 새 부품. 표에서 좋은 줄을 골라 후보로 쓰지 않는다.

| 진입 | 조합 | 전체 매매 | 전체 합계 | 평균 | oos 합계 | 앞 | 뒤 | 2024-10~25-03 |
|---|---|---|---|---|---|---|---|---|
| PB2 | BAR2|all|both|TP3_120 | 150 | +23.7R | +0.158R | +29.8R | +0.0R | +29.8R | -6.1R |
| PB2 | BAR2|all|both|EOD | 150 | +14.3R | +0.095R | +17.9R | -17.5R | +35.5R | -3.6R |
| PB2 | BAR2|all|both|PYR_EOD | 142 | +25.0R | +0.176R | +41.7R | -21.0R | +62.7R | -16.7R |
| PB2_ALLDAY | BAR2|all|both|TP3_120 | 194 | +20.9R | +0.108R | +25.9R | +1.2R | +24.8R | -5.0R |
| PB2_ALLDAY | BAR2|all|both|EOD | 194 | +3.6R | +0.019R | +8.2R | -18.9R | +27.1R | -4.6R |
| PB2_ALLDAY | BAR2|all|both|PYR_EOD | 181 | +11.5R | +0.063R | +31.9R | -19.5R | +51.4R | -20.4R |
| D001 | BAR2|all|both|TP3_120 | 222 | +29.0R | +0.131R | +38.7R | +0.2R | +38.5R | -9.7R |
| D001 | BAR2|all|both|EOD | 222 | +10.1R | +0.046R | +20.1R | -23.8R | +43.9R | -10.0R |
| D001 | BAR2|all|both|PYR_EOD | 205 | +21.8R | +0.107R | +43.4R | -32.4R | +75.8R | -21.5R |
| EMA_PB | BAR2|all|both|TP3_120 | 321 | -11.5R | -0.036R | -5.9R | -8.2R | +2.2R | -5.6R |
| EMA_PB | BAR2|all|both|EOD | 321 | -19.4R | -0.060R | -23.1R | -16.9R | -6.2R | +3.7R |
| EMA_PB | BAR2|all|both|PYR_EOD | 277 | -35.2R | -0.127R | -23.2R | -29.4R | +6.1R | -12.0R |
| ORB30 | BAR2|all|both|TP3_120 | 57 | +3.0R | +0.052R | +2.2R | +0.8R | +1.4R | +0.8R |
| ORB30 | BAR2|all|both|EOD | 57 | +0.6R | +0.011R | -4.6R | -4.3R | -0.3R | +5.3R |
| ORB30 | BAR2|all|both|PYR_EOD | 58 | +0.3R | +0.004R | -10.1R | -14.6R | +4.6R | +10.3R |
| HOD | BAR2|all|both|TP3_120 | 285 | +17.3R | +0.061R | +12.5R | -4.5R | +17.0R | +4.8R |
| HOD | BAR2|all|both|EOD | 285 | -33.0R | -0.116R | -36.6R | -31.8R | -4.8R | +3.6R |
| HOD | BAR2|all|both|PYR_EOD | 255 | -40.7R | -0.160R | -48.8R | -59.8R | +11.0R | +8.1R |
| VWAP_RECLAIM | BAR2|all|both|TP3_120 | 377 | -27.0R | -0.072R | -12.0R | +2.2R | -14.2R | -15.0R |
| VWAP_RECLAIM | BAR2|all|both|EOD | 377 | -24.4R | -0.065R | -12.4R | +11.8R | -24.1R | -12.0R |
| VWAP_RECLAIM | BAR2|all|both|PYR_EOD | 367 | -48.9R | -0.133R | -37.4R | +5.0R | -42.3R | -11.5R |
| NOISE | BAR2|all|both|TP3_120 | 111 | +6.9R | +0.062R | +7.2R | +4.1R | +3.1R | -0.3R |
| NOISE | BAR2|all|both|EOD | 111 | +6.6R | +0.059R | +5.5R | +4.1R | +1.4R | +1.1R |
| NOISE | BAR2|all|both|PYR_EOD | 106 | +13.8R | +0.130R | +5.6R | +9.0R | -3.4R | +8.2R |
| MOM60 | BAR2|all|both|TP3_120 | 50 | +4.8R | +0.097R | +0.7R | +5.4R | -4.7R | +4.1R |
| MOM60 | BAR2|all|both|EOD | 50 | +2.9R | +0.057R | +1.6R | +4.0R | -2.4R | +1.3R |
| MOM60 | BAR2|all|both|PYR_EOD | 49 | +9.6R | +0.196R | +5.2R | +11.5R | -6.3R | +4.4R |
| GAPGO | BAR2|all|both|TP3_120 | 184 | -13.6R | -0.074R | -6.2R | +0.1R | -6.3R | -7.4R |
| GAPGO | BAR2|all|both|EOD | 184 | -32.9R | -0.179R | -26.9R | -12.2R | -14.8R | -6.0R |
| GAPGO | BAR2|all|both|PYR_EOD | 171 | -64.8R | -0.379R | -55.3R | -22.9R | -32.4R | -9.5R |
| VWAP2SD_FADE | BAR2|all|both|TP3_120 | 369 | -22.1R | -0.060R | -10.9R | +0.5R | -11.4R | -11.2R |
| VWAP2SD_FADE | BAR2|all|both|EOD | 369 | -9.9R | -0.027R | +6.2R | +11.1R | -5.0R | -16.0R |
| VWAP2SD_FADE | BAR2|all|both|PYR_EOD | 344 | -83.8R | -0.244R | -62.9R | +13.3R | -76.2R | -20.9R |
| RSI_PB | BAR2|all|both|TP3_120 | 35 | -0.6R | -0.017R | -1.1R | +1.9R | -2.9R | +0.5R |
| RSI_PB | BAR2|all|both|EOD | 35 | -4.8R | -0.137R | -4.2R | +2.1R | -6.3R | -0.6R |
| RSI_PB | BAR2|all|both|PYR_EOD | 30 | -6.7R | -0.225R | -7.9R | -1.6R | -6.3R | +1.1R |
| DRIVE_PB | BAR2|all|both|TP3_120 | 62 | -11.8R | -0.190R | -12.1R | -1.2R | -11.0R | +0.4R |
| DRIVE_PB | BAR2|all|both|EOD | 62 | -11.6R | -0.187R | -12.9R | -1.5R | -11.4R | +1.3R |
| DRIVE_PB | BAR2|all|both|PYR_EOD | 60 | -11.1R | -0.185R | -11.4R | +4.4R | -15.8R | +0.2R |
| PDH_RETEST | BAR2|all|both|TP3_120 | 206 | +7.9R | +0.038R | +7.8R | -8.8R | +16.6R | +0.0R |
| PDH_RETEST | BAR2|all|both|EOD | 206 | +6.9R | +0.034R | +1.7R | -22.2R | +23.9R | +5.2R |
| PDH_RETEST | BAR2|all|both|PYR_EOD | 189 | -5.0R | -0.026R | -18.7R | -35.0R | +16.3R | +13.7R |
| OR15_FAIL | BAR2|all|both|TP3_120 | 259 | -9.7R | -0.037R | -11.5R | +4.4R | -15.9R | +1.8R |
| OR15_FAIL | BAR2|all|both|EOD | 259 | -6.1R | -0.024R | +2.3R | +12.6R | -10.3R | -8.4R |
| OR15_FAIL | BAR2|all|both|PYR_EOD | 243 | -19.1R | -0.079R | -2.1R | +28.8R | -30.9R | -17.0R |
| VOLSPIKE | BAR2|all|both|TP3_120 | 57 | -5.8R | -0.101R | -13.0R | -4.0R | -9.0R | +7.3R |
| VOLSPIKE | BAR2|all|both|EOD | 57 | -8.5R | -0.149R | -23.6R | -9.9R | -13.7R | +15.1R |
| VOLSPIKE | BAR2|all|both|PYR_EOD | 51 | -28.4R | -0.556R | -27.0R | -12.8R | -14.2R | -1.4R |
| VWAP1SD_PB | BAR2|all|both|TP3_120 | 282 | -20.9R | -0.074R | -28.4R | -4.2R | -24.2R | +7.5R |
| VWAP1SD_PB | BAR2|all|both|EOD | 282 | -53.1R | -0.188R | -57.7R | -14.1R | -43.6R | +4.5R |
| VWAP1SD_PB | BAR2|all|both|PYR_EOD | 253 | -91.1R | -0.360R | -84.0R | -39.2R | -44.8R | -7.1R |
| FIRST_BAR | BAR2|all|both|TP3_120 | 105 | +0.1R | +0.001R | -4.0R | -5.9R | +1.9R | +4.1R |
| FIRST_BAR | BAR2|all|both|EOD | 105 | +5.0R | +0.048R | -0.5R | -17.8R | +17.3R | +5.5R |
| FIRST_BAR | BAR2|all|both|PYR_EOD | 102 | +5.8R | +0.057R | -6.9R | -34.4R | +27.5R | +12.7R |
| INSIDE_BREAK | BAR2|all|both|TP3_120 | 407 | -16.1R | -0.039R | -13.0R | -1.8R | -11.2R | -3.1R |
| INSIDE_BREAK | BAR2|all|both|EOD | 407 | +11.9R | +0.029R | -9.2R | -0.6R | -8.7R | +21.2R |
| INSIDE_BREAK | BAR2|all|both|PYR_EOD | 373 | -16.6R | -0.045R | -37.8R | -25.6R | -12.3R | +21.2R |
| OPEN_RECLAIM | BAR2|all|both|TP3_120 | 232 | +5.5R | +0.024R | +7.6R | +17.6R | -10.0R | -2.1R |
| OPEN_RECLAIM | BAR2|all|both|EOD | 232 | +7.2R | +0.031R | +9.3R | +24.8R | -15.6R | -2.0R |
| OPEN_RECLAIM | BAR2|all|both|PYR_EOD | 221 | -42.3R | -0.191R | -38.2R | -14.4R | -23.8R | -4.1R |
| VOL_SURGE | BAR2|all|both|TP3_120 | 65 | -7.5R | -0.116R | -13.7R | -2.2R | -11.5R | +6.2R |
| VOL_SURGE | BAR2|all|both|EOD | 65 | -10.3R | -0.159R | -24.4R | -7.2R | -17.1R | +14.0R |
| VOL_SURGE | BAR2|all|both|PYR_EOD | 64 | -34.3R | -0.536R | -28.8R | -7.8R | -21.0R | -5.6R |
| OR15_FAIL2 | BAR2|all|both|TP3_120 | 281 | -11.0R | -0.039R | -8.2R | +6.5R | -14.6R | -2.9R |
| OR15_FAIL2 | BAR2|all|both|EOD | 281 | -14.1R | -0.050R | +2.5R | +13.9R | -11.4R | -16.5R |
| OR15_FAIL2 | BAR2|all|both|PYR_EOD | 268 | -30.7R | -0.115R | -7.9R | +26.6R | -34.5R | -22.8R |
| FIRST5_DIR | BAR2|all|both|TP3_120 | 368 | -20.6R | -0.056R | -9.9R | -13.6R | +3.7R | -10.7R |
| FIRST5_DIR | BAR2|all|both|EOD | 368 | +5.5R | +0.015R | -0.3R | -11.6R | +11.3R | +5.8R |
| FIRST5_DIR | BAR2|all|both|PYR_EOD | 336 | +12.9R | +0.038R | +24.6R | -27.0R | +51.6R | -11.7R |
| H2_L2 | BAR2|all|both|TP3_120 | 431 | +6.5R | +0.015R | +18.6R | +5.6R | +13.0R | -12.1R |
| H2_L2 | BAR2|all|both|EOD | 431 | -20.8R | -0.048R | -15.1R | -15.9R | +0.8R | -5.7R |
| H2_L2 | BAR2|all|both|PYR_EOD | 402 | -64.4R | -0.160R | -58.1R | -48.0R | -10.1R | -6.3R |
| CAPIT_FADE | BAR2|all|both|TP3_120 | 7 | +2.7R | +0.383R | +3.7R | +2.1R | +1.6R | -1.1R |
| CAPIT_FADE | BAR2|all|both|EOD | 7 | +4.3R | +0.610R | +5.3R | +1.8R | +3.5R | -1.1R |
| CAPIT_FADE | BAR2|all|both|PYR_EOD | 8 | +8.0R | +1.005R | +9.1R | +3.6R | +5.5R | -1.1R |
| FVG_RETRACE | BAR2|all|both|TP3_120 | 413 | -11.8R | -0.028R | -23.1R | -15.1R | -8.0R | +11.4R |
| FVG_RETRACE | BAR2|all|both|EOD | 413 | +19.7R | +0.048R | +11.1R | +19.4R | -8.3R | +8.6R |
| FVG_RETRACE | BAR2|all|both|PYR_EOD | 374 | -25.8R | -0.069R | -17.9R | +11.4R | -29.3R | -7.9R |
| SQUEEZE | BAR2|all|both|TP3_120 | 332 | +24.0R | +0.072R | +13.4R | +3.1R | +10.3R | +10.6R |
| SQUEEZE | BAR2|all|both|EOD | 332 | +20.3R | +0.061R | -3.2R | +12.2R | -15.3R | +23.5R |
| SQUEEZE | BAR2|all|both|PYR_EOD | 286 | -43.7R | -0.153R | -55.0R | -24.9R | -30.1R | +11.4R |
| RED_TO_GREEN | BAR2|all|both|TP3_120 | 133 | +5.3R | +0.040R | +9.1R | +4.5R | +4.6R | -3.8R |
| RED_TO_GREEN | BAR2|all|both|EOD | 133 | +16.1R | +0.121R | +22.4R | -13.5R | +35.9R | -6.3R |
| RED_TO_GREEN | BAR2|all|both|PYR_EOD | 123 | +37.3R | +0.303R | +35.1R | -21.8R | +56.8R | +2.2R |
| VWBF1 | BAR2|all|both|TP3_120 | 430 | -18.6R | -0.043R | -5.1R | +14.9R | -20.0R | -13.5R |
| VWBF1 | BAR2|all|both|EOD | 430 | +21.2R | +0.049R | +15.4R | +42.5R | -27.1R | +5.8R |
| VWBF1 | BAR2|all|both|PYR_EOD | 419 | -35.3R | -0.084R | -23.5R | +26.9R | -50.5R | -11.8R |
| VWBF15 | BAR2|all|both|TP3_120 | 429 | -16.9R | -0.039R | -0.2R | +15.8R | -16.0R | -16.7R |
| VWBF15 | BAR2|all|both|EOD | 429 | -7.8R | -0.018R | +14.0R | +38.4R | -24.4R | -21.8R |
| VWBF15 | BAR2|all|both|PYR_EOD | 413 | -59.2R | -0.143R | -27.6R | +30.5R | -58.1R | -31.6R |
| VWBF2 | BAR2|all|both|TP3_120 | 361 | -14.1R | -0.039R | -4.3R | +15.3R | -19.6R | -9.8R |
| VWBF2 | BAR2|all|both|EOD | 361 | +3.3R | +0.009R | +14.0R | +35.0R | -21.0R | -10.8R |
| VWBF2 | BAR2|all|both|PYR_EOD | 337 | -34.8R | -0.103R | -29.1R | +32.4R | -61.6R | -5.6R |
| VWBF25 | BAR2|all|both|TP3_120 | 198 | -3.7R | -0.019R | +0.4R | +2.6R | -2.1R | -4.2R |
| VWBF25 | BAR2|all|both|EOD | 198 | -5.6R | -0.028R | +3.3R | +3.4R | -0.1R | -8.9R |
| VWBF25 | BAR2|all|both|PYR_EOD | 178 | -25.5R | -0.143R | -17.6R | +3.6R | -21.2R | -7.9R |
| VWBR15 | BAR2|all|both|TP3_120 | 386 | -13.1R | -0.034R | -5.9R | +0.5R | -6.4R | -7.3R |
| VWBR15 | BAR2|all|both|EOD | 386 | -30.5R | -0.079R | -28.3R | -17.4R | -10.8R | -2.3R |
| VWBR15 | BAR2|all|both|PYR_EOD | 342 | -59.6R | -0.174R | -65.7R | -51.4R | -14.3R | +6.1R |
| VWBR2 | BAR2|all|both|TP3_120 | 205 | -6.8R | -0.033R | -11.5R | -3.6R | -7.9R | +4.7R |
| VWBR2 | BAR2|all|both|EOD | 205 | -23.4R | -0.114R | -28.0R | -30.7R | +2.7R | +4.6R |
| VWBR2 | BAR2|all|both|PYR_EOD | 184 | -46.3R | -0.252R | -64.3R | -46.6R | -17.7R | +18.0R |
| BB200_FADE | BAR2|all|both|TP3_120 | 281 | -17.6R | -0.062R | -5.4R | +4.2R | -9.6R | -12.2R |
| BB200_FADE | BAR2|all|both|EOD | 281 | -8.6R | -0.030R | -6.2R | +10.3R | -16.5R | -2.3R |
| BB200_FADE | BAR2|all|both|PYR_EOD | 262 | -16.9R | -0.064R | -4.7R | +36.3R | -41.0R | -12.2R |
| BB200_WALK | BAR2|all|both|TP3_120 | 200 | -20.6R | -0.103R | -13.4R | +4.2R | -17.6R | -7.2R |
| BB200_WALK | BAR2|all|both|EOD | 200 | -53.0R | -0.265R | -34.1R | -8.1R | -26.0R | -18.8R |
| BB200_WALK | BAR2|all|both|PYR_EOD | 178 | -57.8R | -0.325R | -41.7R | -8.0R | -33.7R | -16.1R |
| CONFL_FADE | BAR2|all|both|TP3_120 | 82 | -0.1R | -0.002R | +7.1R | +7.1R | +0.1R | -7.3R |
| CONFL_FADE | BAR2|all|both|EOD | 82 | +3.9R | +0.048R | +13.0R | +13.2R | -0.2R | -9.0R |
| CONFL_FADE | BAR2|all|both|PYR_EOD | 72 | +10.2R | +0.142R | +21.4R | +20.4R | +1.1R | -11.2R |
| AVBF_PDH15 | BAR2|all|both|TP3_120 | 348 | -34.4R | -0.099R | -24.7R | -4.4R | -20.3R | -9.7R |
| AVBF_PDH15 | BAR2|all|both|EOD | 348 | -6.1R | -0.017R | -6.8R | +15.4R | -22.2R | +0.8R |
| AVBF_PDH15 | BAR2|all|both|PYR_EOD | 322 | +0.2R | +0.001R | +8.1R | +29.7R | -21.7R | -7.9R |
| AVBF_PDL15 | BAR2|all|both|TP3_120 | 361 | -23.1R | -0.064R | -20.7R | +13.4R | -34.2R | -2.4R |
| AVBF_PDL15 | BAR2|all|both|EOD | 361 | -48.6R | -0.135R | -43.3R | +19.2R | -62.5R | -5.3R |
| AVBF_PDL15 | BAR2|all|both|PYR_EOD | 346 | -75.1R | -0.217R | -58.6R | +35.0R | -93.6R | -16.4R |
| AVBF_WK15 | BAR2|all|both|TP3_120 | 316 | -20.4R | -0.064R | -10.3R | +8.2R | -18.5R | -10.1R |
| AVBF_WK15 | BAR2|all|both|EOD | 316 | -14.6R | -0.046R | -5.9R | +17.3R | -23.2R | -8.7R |
| AVBF_WK15 | BAR2|all|both|PYR_EOD | 290 | -30.3R | -0.104R | +4.5R | +27.5R | -23.0R | -34.8R |
| AVBF_PDH2 | BAR2|all|both|TP3_120 | 232 | -22.3R | -0.096R | -14.7R | +10.7R | -25.5R | -7.6R |
| AVBF_PDH2 | BAR2|all|both|EOD | 232 | +1.4R | +0.006R | +2.4R | +34.2R | -31.8R | -1.0R |
| AVBF_PDH2 | BAR2|all|both|PYR_EOD | 207 | +25.8R | +0.125R | +17.5R | +51.0R | -33.5R | +8.3R |
| AVBF_WK2 | BAR2|all|both|TP3_120 | 250 | -18.7R | -0.075R | -15.0R | +5.0R | -20.0R | -3.8R |
| AVBF_WK2 | BAR2|all|both|EOD | 250 | -22.8R | -0.091R | -27.0R | +8.2R | -35.2R | +4.2R |
| AVBF_WK2 | BAR2|all|both|PYR_EOD | 224 | -40.2R | -0.179R | -36.1R | +13.5R | -49.6R | -4.1R |
| AVBR_PDH15 | BAR2|all|both|TP3_120 | 273 | +11.9R | +0.044R | +30.6R | +7.4R | +23.2R | -18.7R |
| AVBR_PDH15 | BAR2|all|both|EOD | 273 | -38.6R | -0.141R | -16.3R | -22.6R | +6.2R | -22.2R |
| AVBR_PDH15 | BAR2|all|both|PYR_EOD | 253 | -77.9R | -0.308R | -45.7R | -36.2R | -9.5R | -32.3R |
| AVBR_WK15 | BAR2|all|both|TP3_120 | 265 | -7.1R | -0.027R | +1.8R | -5.0R | +6.8R | -8.9R |
| AVBR_WK15 | BAR2|all|both|EOD | 265 | -14.9R | -0.056R | -16.1R | -22.9R | +6.9R | +1.2R |
| AVBR_WK15 | BAR2|all|both|PYR_EOD | 241 | +1.7R | +0.007R | -8.7R | -14.6R | +6.0R | +10.4R |
| LVL_BREAK_RETEST | BAR2|all|both|TP3_120 | 93 | -2.7R | -0.029R | -2.1R | -9.7R | +7.6R | -0.6R |
| LVL_BREAK_RETEST | BAR2|all|both|EOD | 93 | +3.8R | +0.041R | -10.8R | -17.6R | +6.9R | +14.6R |
| LVL_BREAK_RETEST | BAR2|all|both|PYR_EOD | 79 | +13.3R | +0.168R | +9.6R | -14.3R | +23.9R | +3.7R |
| LIQ_SWEEP | BAR2|all|both|TP3_120 | 185 | +8.2R | +0.044R | +14.0R | +12.9R | +1.1R | -5.8R |
| LIQ_SWEEP | BAR2|all|both|EOD | 185 | +14.3R | +0.077R | +10.8R | +10.5R | +0.3R | +3.5R |
| LIQ_SWEEP | BAR2|all|both|PYR_EOD | 164 | +23.0R | +0.140R | +7.8R | +7.3R | +0.5R | +15.2R |
| BULL_FLAG | BAR2|all|both|TP3_120 | 286 | +9.6R | +0.034R | +4.5R | +0.2R | +4.3R | +5.1R |
| BULL_FLAG | BAR2|all|both|EOD | 286 | +20.0R | +0.070R | +14.2R | -10.2R | +24.4R | +5.8R |
| BULL_FLAG | BAR2|all|both|PYR_EOD | 269 | -5.6R | -0.021R | -17.3R | -27.5R | +10.1R | +11.8R |
| DOUBLE_BOT | BAR2|all|both|TP3_120 | 152 | -3.2R | -0.021R | -0.3R | +3.6R | -3.9R | -3.0R |
| DOUBLE_BOT | BAR2|all|both|EOD | 152 | -14.8R | -0.097R | -19.2R | -4.8R | -14.3R | +4.4R |
| DOUBLE_BOT | BAR2|all|both|PYR_EOD | 127 | -24.3R | -0.191R | -16.7R | +4.0R | -20.7R | -7.6R |
| EMA9_20_CROSS | BAR2|all|both|TP3_120 | 306 | -4.4R | -0.014R | +1.5R | -0.6R | +2.1R | -5.9R |
| EMA9_20_CROSS | BAR2|all|both|EOD | 306 | +3.1R | +0.010R | -4.9R | -12.5R | +7.6R | +8.0R |
| EMA9_20_CROSS | BAR2|all|both|PYR_EOD | 263 | -15.5R | -0.059R | -5.2R | -14.8R | +9.5R | -10.2R |
| RSI_DIV | BAR2|all|both|TP3_120 | 318 | -6.2R | -0.019R | +0.4R | +20.2R | -19.8R | -6.6R |
| RSI_DIV | BAR2|all|both|EOD | 318 | +2.8R | +0.009R | -2.3R | +23.4R | -25.7R | +5.2R |
| RSI_DIV | BAR2|all|both|PYR_EOD | 288 | -25.7R | -0.089R | -33.4R | +18.6R | -52.0R | +7.7R |
| ACD | BAR2|all|both|TP3_120 | 16 | -1.1R | -0.066R | -1.1R | -3.7R | +2.5R | +0.1R |
| ACD | BAR2|all|both|EOD | 16 | +4.4R | +0.278R | +3.7R | -6.4R | +10.1R | +0.8R |
| ACD | BAR2|all|both|PYR_EOD | 20 | +14.4R | +0.721R | +13.1R | -7.0R | +20.1R | +1.3R |
| WEDGE_3PUSH | BAR2|all|both|TP3_120 | 234 | +25.4R | +0.108R | +18.1R | +6.6R | +11.5R | +7.3R |
| WEDGE_3PUSH | BAR2|all|both|EOD | 234 | +13.5R | +0.058R | +2.2R | -1.3R | +3.6R | +11.2R |
| WEDGE_3PUSH | BAR2|all|both|PYR_EOD | 210 | +31.2R | +0.149R | +15.7R | +7.6R | +8.1R | +15.6R |
| MSB | BAR2|all|both|TP3_120 | 362 | -11.5R | -0.032R | -11.3R | -15.8R | +4.4R | -0.2R |
| MSB | BAR2|all|both|EOD | 362 | -37.5R | -0.104R | -43.2R | -26.8R | -16.4R | +5.8R |
| MSB | BAR2|all|both|PYR_EOD | 342 | -27.5R | -0.081R | -55.8R | -32.0R | -23.8R | +28.2R |
| ABCD | BAR2|all|both|TP3_120 | 212 | -15.0R | -0.071R | -12.5R | -10.3R | -2.2R | -2.5R |
| ABCD | BAR2|all|both|EOD | 212 | -20.0R | -0.095R | -26.1R | -17.3R | -8.8R | +6.1R |
| ABCD | BAR2|all|both|PYR_EOD | 194 | -26.2R | -0.135R | -34.3R | -20.3R | -14.0R | +8.1R |
| GAP_FADE | BAR2|all|both|TP3_120 | 44 | +4.6R | +0.104R | +1.9R | -2.9R | +4.9R | +2.6R |
| GAP_FADE | BAR2|all|both|EOD | 44 | +25.7R | +0.585R | +28.0R | -1.6R | +29.6R | -2.2R |
| GAP_FADE | BAR2|all|both|PYR_EOD | 28 | +5.1R | +0.181R | +6.3R | -5.4R | +11.7R | -1.2R |
| TURTLE_SOUP | BAR2|all|both|TP3_120 | 58 | +9.3R | +0.161R | +11.5R | +4.9R | +6.6R | -2.2R |
| TURTLE_SOUP | BAR2|all|both|EOD | 58 | +9.2R | +0.158R | +14.8R | -0.0R | +14.8R | -5.6R |
| TURTLE_SOUP | BAR2|all|both|PYR_EOD | 49 | +16.4R | +0.335R | +22.5R | -3.5R | +26.1R | -6.1R |
| PIN_BAR | BAR2|all|both|TP3_120 | 246 | -12.4R | -0.050R | -21.3R | -5.2R | -16.2R | +8.9R |
| PIN_BAR | BAR2|all|both|EOD | 246 | +6.2R | +0.025R | -17.0R | -0.6R | -16.5R | +23.2R |
| PIN_BAR | BAR2|all|both|PYR_EOD | 218 | -30.8R | -0.141R | -33.3R | -1.6R | -31.7R | +2.5R |
| SPRING | BAR2|all|both|TP3_120 | 237 | +2.8R | +0.012R | -1.9R | -6.2R | +4.3R | +4.7R |
| SPRING | BAR2|all|both|EOD | 237 | +14.4R | +0.061R | +2.2R | -7.9R | +10.1R | +12.2R |
| SPRING | BAR2|all|both|PYR_EOD | 205 | -13.7R | -0.067R | -22.8R | -14.8R | -8.0R | +9.1R |
| OUTSIDE_REV | BAR2|all|both|TP3_120 | 168 | +0.2R | +0.001R | +1.4R | -1.1R | +2.5R | -1.2R |
| OUTSIDE_REV | BAR2|all|both|EOD | 168 | +10.0R | +0.060R | +5.4R | +16.1R | -10.7R | +4.6R |
| OUTSIDE_REV | BAR2|all|both|PYR_EOD | 155 | -22.1R | -0.143R | -20.2R | -0.4R | -19.8R | -1.9R |
| CONNORS_RSI2 | BAR2|all|both|TP3_120 | 380 | -15.7R | -0.041R | -15.2R | -26.6R | +11.3R | -0.5R |
| CONNORS_RSI2 | BAR2|all|both|EOD | 380 | +31.7R | +0.083R | +21.0R | -37.1R | +58.0R | +10.7R |
| CONNORS_RSI2 | BAR2|all|both|PYR_EOD | 204 | +43.1R | +0.211R | +34.0R | -33.5R | +67.5R | +9.1R |
| NR4_BREAK | BAR2|all|both|TP3_120 | 406 | -43.9R | -0.108R | -35.5R | -14.2R | -21.3R | -8.4R |
| NR4_BREAK | BAR2|all|both|EOD | 406 | -12.7R | -0.031R | -35.4R | -21.0R | -14.4R | +22.7R |
| NR4_BREAK | BAR2|all|both|PYR_EOD | 383 | -46.2R | -0.121R | -61.2R | -34.3R | -26.9R | +15.0R |
| KELTNER_BREAK | BAR2|all|both|TP3_120 | 346 | -8.9R | -0.026R | -2.5R | -9.8R | +7.3R | -6.3R |
| KELTNER_BREAK | BAR2|all|both|EOD | 346 | -50.8R | -0.147R | -46.0R | -35.4R | -10.6R | -4.8R |
| KELTNER_BREAK | BAR2|all|both|PYR_EOD | 317 | -59.1R | -0.186R | -57.4R | -44.3R | -13.1R | -1.7R |
| DONCHIAN20 | BAR2|all|both|TP3_120 | 232 | -1.0R | -0.004R | +0.6R | +3.8R | -3.2R | -1.6R |
| DONCHIAN20 | BAR2|all|both|EOD | 232 | -5.1R | -0.022R | -7.6R | +2.5R | -10.1R | +2.4R |
| DONCHIAN20 | BAR2|all|both|PYR_EOD | 210 | -10.0R | -0.048R | -3.6R | -1.8R | -1.8R | -6.4R |
| OPEN_BREAK_FAIL | BAR2|all|both|TP3_120 | 155 | +17.8R | +0.115R | +9.4R | +7.9R | +1.5R | +8.4R |
| OPEN_BREAK_FAIL | BAR2|all|both|EOD | 155 | +16.5R | +0.107R | +1.6R | -0.2R | +1.8R | +15.0R |
| OPEN_BREAK_FAIL | BAR2|all|both|PYR_EOD | 149 | -17.1R | -0.115R | -16.9R | -6.7R | -10.2R | -0.2R |
| PDC_RECLAIM_FAIL | BAR2|all|both|TP3_120 | 66 | -5.0R | -0.076R | +0.2R | +1.5R | -1.3R | -5.3R |
| PDC_RECLAIM_FAIL | BAR2|all|both|EOD | 66 | -8.2R | -0.124R | -3.5R | -4.0R | +0.5R | -4.6R |
| PDC_RECLAIM_FAIL | BAR2|all|both|PYR_EOD | 63 | -12.1R | -0.193R | -3.9R | -10.9R | +7.1R | -8.3R |
| STOCH_CROSS | BAR2|all|both|TP3_120 | 440 | -27.9R | -0.063R | -24.0R | -11.6R | -12.4R | -3.9R |
| STOCH_CROSS | BAR2|all|both|EOD | 440 | -23.7R | -0.054R | -29.0R | -22.2R | -6.8R | +5.3R |
| STOCH_CROSS | BAR2|all|both|PYR_EOD | 410 | -28.0R | -0.068R | -54.8R | -30.0R | -24.8R | +26.8R |
| CCI_REV | BAR2|all|both|TP3_120 | 442 | -50.4R | -0.114R | -48.7R | -5.2R | -43.4R | -1.8R |
| CCI_REV | BAR2|all|both|EOD | 442 | -24.2R | -0.055R | -38.9R | -10.6R | -28.4R | +14.7R |
| CCI_REV | BAR2|all|both|PYR_EOD | 406 | -7.3R | -0.018R | -11.5R | +44.4R | -55.9R | +4.1R |
| EMA_STRETCH_FADE | BAR2|all|both|TP3_120 | 309 | -11.1R | -0.036R | -7.1R | +10.4R | -17.5R | -4.1R |
| EMA_STRETCH_FADE | BAR2|all|both|EOD | 309 | +9.3R | +0.030R | +9.2R | +34.2R | -24.9R | +0.0R |
| EMA_STRETCH_FADE | BAR2|all|both|PYR_EOD | 281 | +12.0R | +0.043R | +9.7R | +60.9R | -51.2R | +2.3R |
| SUPERTREND_FLIP | BAR2|all|both|TP3_120 | 150 | -2.8R | -0.018R | -2.8R | -2.0R | -0.7R | +0.0R |
| SUPERTREND_FLIP | BAR2|all|both|EOD | 150 | -5.0R | -0.033R | -11.8R | -7.4R | -4.4R | +6.8R |
| SUPERTREND_FLIP | BAR2|all|both|PYR_EOD | 142 | -13.1R | -0.092R | -13.3R | -14.8R | +1.5R | +0.1R |
| MFI_REV | BAR2|all|both|TP3_120 | 284 | -3.5R | -0.012R | -2.1R | +6.6R | -8.7R | -1.4R |
| MFI_REV | BAR2|all|both|EOD | 284 | -10.1R | -0.036R | -16.4R | +10.3R | -26.7R | +6.2R |
| MFI_REV | BAR2|all|both|PYR_EOD | 240 | -49.6R | -0.207R | -48.5R | -3.6R | -44.9R | -1.2R |
| NVDA_LAG | BAR2|all|both|TP3_120 | 241 | +10.9R | +0.045R | +10.9R | +8.5R | +2.4R | -0.1R |
| NVDA_LAG | BAR2|all|both|EOD | 241 | +5.5R | +0.023R | +14.0R | -6.0R | +19.9R | -8.5R |
| NVDA_LAG | BAR2|all|both|PYR_EOD | 217 | -26.0R | -0.120R | -15.3R | -21.6R | +6.3R | -10.7R |
| QQQ_DIV | BAR2|all|both|TP3_120 | 87 | +6.9R | +0.080R | +4.1R | +5.9R | -1.8R | +2.8R |
| QQQ_DIV | BAR2|all|both|EOD | 87 | -18.2R | -0.210R | -22.7R | -5.8R | -16.9R | +4.4R |
| QQQ_DIV | BAR2|all|both|PYR_EOD | 71 | -28.6R | -0.403R | -29.8R | -3.8R | -26.0R | +1.1R |
| LEV_REBAL_LATE | BAR2|all|both|TP3_120 | 33 | +3.1R | +0.095R | +2.4R | +0.7R | +1.7R | +0.7R |
| LEV_REBAL_LATE | BAR2|all|both|EOD | 33 | +4.1R | +0.125R | +3.1R | +0.9R | +2.2R | +1.0R |
| LEV_REBAL_LATE | BAR2|all|both|PYR_EOD | 20 | +8.8R | +0.441R | +2.2R | +2.2R | +0.1R | +6.6R |
| OBV_ACCUM | BAR2|all|both|TP3_120 | 378 | -8.6R | -0.023R | -10.0R | -14.5R | +4.4R | +1.4R |
| OBV_ACCUM | BAR2|all|both|EOD | 378 | -14.9R | -0.039R | -14.8R | -20.3R | +5.5R | -0.1R |
| OBV_ACCUM | BAR2|all|both|PYR_EOD | 315 | -33.8R | -0.107R | -33.7R | -18.9R | -14.9R | -0.1R |
| PSAR_FLIP | BAR2|all|both|TP3_120 | 365 | -2.8R | -0.008R | +0.6R | -1.7R | +2.3R | -3.4R |
| PSAR_FLIP | BAR2|all|both|EOD | 365 | -21.7R | -0.060R | -24.3R | -8.0R | -16.3R | +2.6R |
| PSAR_FLIP | BAR2|all|both|PYR_EOD | 356 | -42.7R | -0.120R | -30.7R | -11.5R | -19.2R | -11.9R |
| PIVOT_FADE | BAR2|all|both|TP3_120 | 214 | -15.6R | -0.073R | -4.9R | +8.1R | -13.0R | -10.7R |
| PIVOT_FADE | BAR2|all|both|EOD | 214 | -8.9R | -0.041R | -0.6R | +9.2R | -9.8R | -8.3R |
| PIVOT_FADE | BAR2|all|both|PYR_EOD | 206 | +2.0R | +0.010R | +6.6R | +13.7R | -7.0R | -4.6R |
| BB20_REENTRY | BAR2|all|both|TP3_120 | 415 | -42.1R | -0.101R | -35.2R | -17.4R | -17.8R | -6.9R |
| BB20_REENTRY | BAR2|all|both|EOD | 415 | -34.7R | -0.084R | -27.1R | -31.1R | +3.9R | -7.6R |
| BB20_REENTRY | BAR2|all|both|PYR_EOD | 368 | -61.3R | -0.167R | -46.6R | -22.4R | -24.3R | -14.7R |
| ADX_DI_CROSS | BAR2|all|both|TP3_120 | 355 | -29.1R | -0.082R | -22.4R | -10.3R | -12.1R | -6.7R |
| ADX_DI_CROSS | BAR2|all|both|EOD | 355 | -55.3R | -0.156R | -50.4R | -16.0R | -34.5R | -4.9R |
| ADX_DI_CROSS | BAR2|all|both|PYR_EOD | 318 | -87.8R | -0.276R | -68.3R | -12.4R | -55.9R | -19.5R |
| HMA_TURN | BAR2|all|both|TP3_120 | 441 | +4.3R | +0.010R | -0.2R | +8.9R | -9.2R | +4.6R |
| HMA_TURN | BAR2|all|both|EOD | 441 | +21.1R | +0.048R | -7.3R | +17.9R | -25.2R | +28.4R |
| HMA_TURN | BAR2|all|both|PYR_EOD | 426 | -40.0R | -0.094R | -70.6R | -2.4R | -68.2R | +30.6R |
| FORCE_PB | BAR2|all|both|TP3_120 | 440 | -28.7R | -0.065R | -20.1R | -6.8R | -13.3R | -8.6R |
| FORCE_PB | BAR2|all|both|EOD | 440 | -5.4R | -0.012R | +2.1R | +18.8R | -16.7R | -7.5R |
| FORCE_PB | BAR2|all|both|PYR_EOD | 425 | -23.0R | -0.054R | -3.1R | +17.8R | -20.9R | -19.8R |
| WILLR_REV | BAR2|all|both|TP3_120 | 410 | -60.5R | -0.148R | -49.7R | -11.4R | -38.3R | -10.8R |
| WILLR_REV | BAR2|all|both|EOD | 410 | -8.4R | -0.021R | -13.4R | +15.7R | -29.2R | +5.0R |
| WILLR_REV | BAR2|all|both|PYR_EOD | 384 | -61.8R | -0.161R | -62.4R | -19.5R | -42.9R | +0.6R |
| ATR_EXPAND | BAR2|all|both|TP3_120 | 139 | -16.2R | -0.116R | -19.1R | -20.5R | +1.4R | +2.9R |
| ATR_EXPAND | BAR2|all|both|EOD | 139 | -31.6R | -0.227R | -34.7R | -24.6R | -10.1R | +3.1R |
| ATR_EXPAND | BAR2|all|both|PYR_EOD | 131 | -38.7R | -0.296R | -57.3R | -30.3R | -27.0R | +18.6R |
| ICHI_TK | BAR2|all|both|TP3_120 | 365 | -14.2R | -0.039R | -6.0R | +3.8R | -9.8R | -8.2R |
| ICHI_TK | BAR2|all|both|EOD | 365 | +7.2R | +0.020R | +6.9R | +22.6R | -15.7R | +0.3R |
| ICHI_TK | BAR2|all|both|PYR_EOD | 300 | -31.6R | -0.105R | -24.8R | -8.8R | -16.0R | -6.8R |
| MACD_HIST_FLIP | BAR2|all|both|TP3_120 | 407 | +16.8R | +0.041R | +10.7R | +5.4R | +5.2R | +6.1R |
| MACD_HIST_FLIP | BAR2|all|both|EOD | 407 | +27.2R | +0.067R | +11.4R | +14.4R | -3.0R | +15.8R |
| MACD_HIST_FLIP | BAR2|all|both|PYR_EOD | 375 | -22.9R | -0.061R | -25.4R | -19.2R | -6.3R | +2.5R |
| CMF_CROSS | BAR2|all|both|TP3_120 | 396 | +9.6R | +0.024R | +16.6R | +2.3R | +14.3R | -6.9R |
| CMF_CROSS | BAR2|all|both|EOD | 396 | +6.2R | +0.016R | +12.3R | +11.5R | +0.9R | -6.1R |
| CMF_CROSS | BAR2|all|both|PYR_EOD | 354 | -89.2R | -0.252R | -66.0R | -42.8R | -23.1R | -23.3R |
| NVDA_NEWHIGH | BAR2|all|both|TP3_120 | 240 | -1.7R | -0.007R | -5.5R | +2.8R | -8.3R | +3.8R |
| NVDA_NEWHIGH | BAR2|all|both|EOD | 240 | -18.0R | -0.075R | -21.8R | -20.9R | -0.9R | +3.8R |
| NVDA_NEWHIGH | BAR2|all|both|PYR_EOD | 215 | -63.8R | -0.297R | -37.8R | -22.4R | -15.4R | -26.0R |
| PDMID_REJECT | BAR2|all|both|TP3_120 | 138 | -1.8R | -0.013R | -6.3R | -9.5R | +3.2R | +4.6R |
| PDMID_REJECT | BAR2|all|both|EOD | 138 | +17.5R | +0.127R | +14.9R | -17.3R | +32.2R | +2.6R |
| PDMID_REJECT | BAR2|all|both|PYR_EOD | 133 | +30.0R | +0.225R | +21.6R | -17.7R | +39.3R | +8.4R |
| ★EMA_RIBBON_FLIP | BAR2|all|both|TP3_120 | 428 | -34.0R | -0.079R | -16.4R | +2.8R | -19.2R | -17.6R |
| ★EMA_RIBBON_FLIP | BAR2|all|both|EOD | 428 | -70.5R | -0.165R | -48.5R | -7.6R | -40.9R | -22.0R |
| ★EMA_RIBBON_FLIP | BAR2|all|both|PYR_EOD | 396 | -95.7R | -0.242R | -78.0R | -14.5R | -63.5R | -17.7R |
| ★STOCHRSI_CROSS | BAR2|all|both|TP3_120 | 442 | -29.4R | -0.067R | -22.2R | -12.4R | -9.8R | -7.2R |
| ★STOCHRSI_CROSS | BAR2|all|both|EOD | 442 | -44.7R | -0.101R | -32.4R | -7.7R | -24.7R | -12.3R |
| ★STOCHRSI_CROSS | BAR2|all|both|PYR_EOD | 422 | -122.1R | -0.289R | -116.2R | -40.4R | -75.8R | -5.9R |
| ★BB20_WALK | BAR2|all|both|TP3_120 | 401 | -5.7R | -0.014R | -17.1R | -5.6R | -11.5R | +11.4R |
| ★BB20_WALK | BAR2|all|both|EOD | 401 | -63.9R | -0.159R | -78.7R | -28.9R | -49.9R | +14.8R |
| ★BB20_WALK | BAR2|all|both|PYR_EOD | 351 | -94.4R | -0.269R | -99.2R | -29.9R | -69.2R | +4.8R |
| ★VOL_DRYUP_BREAK | BAR2|all|both|TP3_120 | 60 | -1.8R | -0.030R | -7.7R | -1.8R | -5.8R | +5.9R |
| ★VOL_DRYUP_BREAK | BAR2|all|both|EOD | 60 | -12.8R | -0.213R | -13.9R | -4.2R | -9.7R | +1.1R |
| ★VOL_DRYUP_BREAK | BAR2|all|both|PYR_EOD | 50 | -18.5R | -0.370R | -18.0R | -7.9R | -10.1R | -0.5R |
| ★ENGULF_AFTER_DROP | BAR2|all|both|TP3_120 | 435 | -32.3R | -0.074R | -38.1R | -34.6R | -3.5R | +5.8R |
| ★ENGULF_AFTER_DROP | BAR2|all|both|EOD | 435 | -37.3R | -0.086R | -45.6R | -35.2R | -10.4R | +8.3R |
| ★ENGULF_AFTER_DROP | BAR2|all|both|PYR_EOD | 424 | -49.9R | -0.118R | -70.1R | -16.9R | -53.2R | +20.2R |

## 워크포워드 — 매달 직전 성적만 보고 고른 조합의 다음 달 성적 (표본 밖)

| 학습 창 | 점수 | 고르는 수 | oos 전체 | 앞 2025-04~09 | 뒤 2025-10~ |
|---|---|---|---|---|---|
| 3개월 | sum | 1 | 151회 · 합계 -54.2R · 평균 -0.359R · 승률 17% · 낙폭 -64.9R · t -1.91 | 50회 · 합계 -39.3R · 평균 -0.786R · 승률 10% · 낙폭 -39.3R · t -3.37 | 101회 · 합계 -14.8R · 평균 -0.147R · 승률 21% · 낙폭 -25.6R · t -0.58 |
| 3개월 | sum | 5 | 219회 · 합계 -61.5R · 평균 -0.281R · 승률 18% · 낙폭 -85.9R · t -1.30 | 81회 · 합계 -73.8R · 평균 -0.911R · 승률 10% · 낙폭 -73.8R · t -5.47 | 138회 · 합계 +12.3R · 평균 +0.089R · 승률 22% · 낙폭 -33.7R · t 0.28 |
| 3개월 | sum | 20 | 316회 · 합계 -123.0R · 평균 -0.389R · 승률 18% · 낙폭 -128.3R · t -2.59 | 122회 · 합계 -94.8R · 평균 -0.777R · 승률 16% · 낙폭 -95.6R · t -4.64 | 194회 · 합계 -28.2R · 평균 -0.145R · 승률 19% · 낙폭 -65.2R · t -0.66 |
| 3개월 | lcb | 1 | 64회 · 합계 -8.5R · 평균 -0.133R · 승률 23% · 낙폭 -32.8R · t -0.41 | 33회 · 합계 -25.7R · 평균 -0.779R · 승률 12% · 낙폭 -27.4R · t -3.57 | 31회 · 합계 +17.2R · 평균 +0.555R · 승률 35% · 낙폭 -8.5R · t 0.92 |
| 3개월 | lcb | 5 | 138회 · 합계 -1.6R · 평균 -0.012R · 승률 25% · 낙폭 -29.3R · t -0.06 | 51회 · 합계 -26.8R · 평균 -0.525R · 승률 14% · 낙폭 -29.0R · t -2.15 | 87회 · 합계 +25.1R · 평균 +0.289R · 승률 31% · 낙폭 -10.6R · t 1.05 |
| 3개월 | lcb | 20 | 232회 · 합계 -0.1R · 평균 -0.000R · 승률 28% · 낙폭 -39.2R · t -0.00 | 84회 · 합계 -34.4R · 평균 -0.410R · 승률 24% · 낙폭 -39.2R · t -3.12 | 148회 · 합계 +34.4R · 평균 +0.232R · 승률 31% · 낙폭 -19.6R · t 1.10 |
| 6개월 | sum | 1 | 95회 · 합계 -78.0R · 평균 -0.821R · 승률 7% · 낙폭 -78.0R · t -2.64 | 32회 · 합계 -39.0R · 평균 -1.218R · 승률 3% · 낙폭 -39.0R · t -10.41 | 63회 · 합계 -39.0R · 평균 -0.620R · 승률 10% · 낙폭 -57.4R · t -1.33 |
| 6개월 | sum | 5 | 197회 · 합계 -68.1R · 평균 -0.346R · 승률 14% · 낙폭 -91.3R · t -1.34 | 82회 · 합계 -79.5R · 평균 -0.969R · 승률 11% · 낙폭 -82.0R · t -5.90 | 115회 · 합계 +11.4R · 평균 +0.099R · 승률 17% · 낙폭 -47.6R · t 0.23 |
| 6개월 | sum | 20 | 302회 · 합계 -72.4R · 평균 -0.240R · 승률 20% · 낙폭 -130.3R · t -1.30 | 121회 · 합계 -108.6R · 평균 -0.898R · 승률 13% · 낙폭 -108.6R · t -6.50 | 181회 · 합계 +36.2R · 평균 +0.200R · 승률 24% · 낙폭 -43.5R · t 0.69 |
| 6개월 | lcb | 1 | 29회 · 합계 -6.9R · 평균 -0.238R · 승률 17% · 낙폭 -12.3R · t -0.38 | 11회 · 합계 +1.9R · 평균 +0.173R · 승률 27% · 낙폭 -12.3R · t 0.16 | 18회 · 합계 -8.8R · 평균 -0.489R · 승률 11% · 낙폭 -11.2R · t -0.63 |
| 6개월 | lcb | 5 | 83회 · 합계 -39.3R · 평균 -0.473R · 승률 18% · 낙폭 -39.3R · t -2.01 | 27회 · 합계 -17.1R · 평균 -0.632R · 승률 19% · 낙폭 -21.5R · t -2.29 | 56회 · 합계 -22.2R · 평균 -0.396R · 승률 18% · 낙폭 -25.9R · t -1.23 |
| 6개월 | lcb | 20 | 191회 · 합계 -6.2R · 평균 -0.032R · 승률 26% · 낙폭 -35.2R · t -0.15 | 68회 · 합계 -18.1R · 평균 -0.266R · 승률 28% · 낙폭 -28.2R · t -1.53 | 123회 · 합계 +11.9R · 평균 +0.097R · 승률 24% · 낙폭 -23.7R · t 0.29 |
| 12개월 | sum | 1 | 96회 · 합계 -43.6R · 평균 -0.454R · 승률 10% · 낙폭 -65.2R · t -1.44 | 31회 · 합계 -39.6R · 평균 -1.279R · 승률 0% · 낙폭 -39.6R · t -12.36 | 65회 · 합계 -4.0R · 평균 -0.061R · 승률 15% · 낙폭 -30.6R · t -0.13 |
| 12개월 | sum | 5 | 206회 · 합계 -34.5R · 평균 -0.168R · 승률 14% · 낙폭 -89.2R · t -0.55 | 74회 · 합계 -77.4R · 평균 -1.047R · 승률 8% · 낙폭 -81.5R · t -6.42 | 132회 · 합계 +42.9R · 평균 +0.325R · 승률 17% · 낙폭 -42.6R · t 0.71 |
| 12개월 | sum | 20 | 353회 · 합계 -107.8R · 평균 -0.305R · 승률 20% · 낙폭 -144.4R · t -1.71 | 122회 · 합계 -103.3R · 평균 -0.847R · 승률 16% · 낙폭 -103.9R · t -6.77 | 231회 · 합계 -4.5R · 평균 -0.020R · 승률 22% · 낙폭 -60.9R · t -0.07 |
| 12개월 | lcb | 1 | 16회 · 합계 -15.5R · 평균 -0.967R · 승률 12% · 낙폭 -18.1R · t -2.51 | 10회 · 합계 -14.1R · 평균 -1.415R · 승률 10% · 낙폭 -14.1R · t -4.00 | 6회 · 합계 -1.3R · 평균 -0.221R · 승률 17% · 낙폭 -3.9R · t -0.28 |
| 12개월 | lcb | 5 | 53회 · 합계 -10.2R · 평균 -0.192R · 승률 25% · 낙폭 -21.1R · t -0.74 | 25회 · 합계 -15.5R · 평균 -0.618R · 승률 12% · 낙폭 -21.1R · t -1.76 | 28회 · 합계 +5.3R · 평균 +0.188R · 승률 36% · 낙폭 -7.6R · t 0.50 |
| 12개월 | lcb | 20 | 116회 · 합계 -4.0R · 평균 -0.035R · 승률 25% · 낙폭 -28.0R · t -0.18 | 52회 · 합계 -25.3R · 평균 -0.486R · 승률 19% · 낙폭 -28.0R · t -2.86 | 64회 · 합계 +21.3R · 평균 +0.332R · 승률 30% · 낙폭 -12.4R · t 1.06 |

별도 줄 — 다양성 선택(6개월·lcb·진입 다른 5개): oos 115회 · 합계 -31.0R · 평균 -0.269R · 승률 23% · 낙폭 -36.9R · t -1.34 · 앞 40회 · 합계 -10.4R · 평균 -0.261R · 승률 28% · 낙폭 -22.8R · t -1.00 · 뒤 75회 · 합계 -20.5R · 평균 -0.273R · 승률 20% · 낙폭 -29.5R · t -0.99

**대표(v12 사전 등록: 6개월 · lcb · 최소 매매 30 · 서로 다른 청산 5개)**: oos 216회 · 합계 +0.9R · 평균 +0.004R · 승률 27% · 낙폭 -39.4R · t 0.03 · 앞 77회 · 합계 -13.6R · 평균 -0.177R · 승률 26% · 낙폭 -23.9R · t -1.01 · 뒤 139회 · 합계 +14.5R · 평균 +0.105R · 승률 27% · 낙폭 -21.5R · t 0.48
참고(v11 대표, 청산 중복 허용): oos 173회 · 합계 +13.5R · 평균 +0.078R · 승률 24% · 낙폭 -31.4R · t 0.31
참고(v10 까지 대표, 최소 매매 8): oos 83회 · 합계 -39.3R · 평균 -0.473R · 승률 18% · 낙폭 -39.3R · t -2.01

선택 규칙 18가지를 다 보여 준다(이것도 고르면 착시). 미리 정한 대표값 = **6개월 · lcb · 최소 매매 30 · 서로 다른 청산 5개** (queue_i.md 사전 등록).

### 대표 워크포워드(6개월·lcb·최소 매매 30·청산 다른 5개)가 달마다 고른 조합

- 2025-04: MACD_HIST_FLIP|MKT|BAR|move30>=1.5%|both|PYR_EOD / MACD_HIST_FLIP|MKT|BAR|move30>=1.5%|both|EOD / MACD_HIST_FLIP|MKT|BAR|move30>=1.5%|both|T90 / MACD_HIST_FLIP|MKT|BAR|move30>=1.5%|both|HALF2_BE / MACD_HIST_FLIP|MKT|BAR|move30>=1.5%|both|PYR_TRAIL
- 2025-05: NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_EOD / MACD_HIST_FLIP|MKT|BAR|move30>=1.5%|both|T90 / MACD_HIST_FLIP|MKT|BAR|move30>=1.5%|both|EOD / MACD_HIST_FLIP|MKT|BAR|move30>=1.5%|both|T60
- 2025-06: NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / EMA9_20_CROSS|MKT|BAR|ret5_cold|both|PYR_EOD / EMA_RIBBON_FLIP|LIM-0.1%|BAR|vix9_fear|long|TRAIL_VWAP / HOD|LIM-0.1%|BAR|gap>=1%|regime50|T90 / OUTSIDE_REV|LIM_VWAP|BAR|all|both|EOD
- 2025-07: NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / EMA_RIBBON_FLIP|LIM-0.1%|BAR|vix9_fear|long|PYR_EOD / EMA_RIBBON_FLIP|LIM-0.1%|BAR|vix9_fear|long|TRAIL_VWAP / HMA_TURN|MKT|FIX1.5|ib30_wide|both|TP5_EOD / MACD_HIST_FLIP|MKT|BAR|vix_hi|both|T90
- 2025-08: AVBF_PDH2|LIM-0.1%|BAR|move30>=1.5%|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / FVG_RETRACE|MKT|BAR|vix_hi|both|EOD / FVG_RETRACE|MKT|BAR|ret5_cold|both|TRAIL_VWAP / HMA_TURN|MKT|FIX1.5|ib30_wide|both|TP5_EOD
- 2025-09: AVBF_PDH2|LIM-0.1%|BAR|prev_up|both|PYR_EOD / VWBF1|MKT|BAR2|vix_hi|both|EOD / VWBF1|LIM_VWAP|BAR|vix_hi|both|BE3 / VWBF15|LIM_VWAP|BAR|vix_hi|both|PYR_TRAIL / AVBF_WK15|MKT|BAR|ret5_hot|both|TP5_EOD
- 2025-10: AVBF_PDH2|LIM-0.1%|BAR|prev_up|both|PYR_EOD / PIVOT_FADE|LIM-0.1%|BAR|gap_in_range|both|TP5_EOD / PIVOT_FADE|LIM-0.1%|BAR|gap_in_range|both|EOD / PIVOT_FADE|LIM-0.1%|BAR|gap_in_range|both|HALF2_BE / PIVOT_FADE|LIM-0.1%|BAR|rvol30<1|both|PYR_TRAIL
- 2025-11: WEDGE_3PUSH|LIM_VWAP|BAR|gap_out_range|both|PYR_EOD / WEDGE_3PUSH|LIM_VWAP|BAR|gap_out_range|both|TP5_EOD / WEDGE_3PUSH|LIM_VWAP|BAR|gap>=1%|both|PYR_TRAIL / RED_TO_GREEN|MKT|BAR|rvol30<1|both|T30 / WEDGE_3PUSH|LIM_VWAP|BAR|gap_out_range|both|EOD
- 2025-12: AVBR_WK15|LIM-0.1%|BAR|prev_down|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|T30 / WEDGE_3PUSH|LIM_VWAP|BAR|gap_out_range|both|TP5_EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|PYR_TRAIL / EMA9_20_CROSS|MKT|FIX1.5|vix_hi|both|TP3_120
- 2026-01: RED_TO_GREEN|LIM-0.1%|BAR|rvol30<1|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|PYR_TRAIL / SQUEEZE|LIM-0.1%|BAR|dow_ex_mon_fri|long|TP5_EOD / SQUEEZE|LIM-0.1%|BAR|dow_tue_thu|long|EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|TRAIL_ATR
- 2026-02: EMA_RIBBON_FLIP|MKT|BAR|gap<1%|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|PYR_TRAIL / EMA_RIBBON_FLIP|MKT|BAR|gap<1%|both|TP5_EOD / EMA_RIBBON_FLIP|MKT|BAR|gap<1%|both|EOD / EMA_RIBBON_FLIP|MKT|BAR|ib30_wide|both|BE3
- 2026-03: RED_TO_GREEN|MKT|BAR|all|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|all|both|PYR_TRAIL / EMA_RIBBON_FLIP|MKT|BAR|ib30_wide|both|BE3 / EMA_RIBBON_FLIP|MKT|BAR|ib30_wide|both|TP5_EOD / EMA_RIBBON_FLIP|LIM-0.1%|BAR|ib30_wide|both|T60
- 2026-04: RED_TO_GREEN|MKT|BAR|all|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|all|both|EOD / EMA_RIBBON_FLIP|MKT|BAR|ib30_wide|both|TP5_EOD / EMA_RIBBON_FLIP|MKT|BAR|ib30_wide|both|BE3 / EMA_RIBBON_FLIP|LIM-0.1%|BAR|ib30_wide|both|T60
- 2026-05: NVDA_LAG|LIM-0.1%|BAR|dow_tue_thu|both|PYR_EOD / NVDA_LAG|LIM-0.1%|BAR|dow_ex_mon_fri|both|PYR_TRAIL / EMA_RIBBON_FLIP|LIM-0.1%|BAR|ib30_wide|both|TP5_EOD / NVDA_LAG|LIM_VWAP|BAR|all|both|EOD / EMA_RIBBON_FLIP|LIM-0.1%|BAR|ib30_wide|both|T90
- 2026-06: H2_L2|LIM_VWAP|BAR|all|regime50|PYR_EOD / D001|LIM-0.1%|FIX1.5|gap>=1%|regime50|PYR_TRAIL / OBV_ACCUM|MKT|BAR|move30>=1.5%|regime50|T90 / D001|LIM-0.1%|FIX1.5|gap>=1%|regime50|EOD / SQUEEZE|MKT|BAR|ib30_wide|both|T60
- 2026-07: H2_L2|LIM_VWAP|BAR|all|regime50|PYR_EOD / H2_L2|LIM-0.1%|BAR|vix_calm|regime50|PYR_TRAIL / D001|MKT|BAR3|ib30_wide|both|T60 / H2_L2|LIM_VWAP|BAR|all|regime50|EOD / D001|MKT|BAR3|ib30_wide|both|T90
- 2026-08: H2_L2|LIM_VWAP|BAR|prev_up|both|PYR_EOD / H2_L2|LIM_VWAP|BAR|all|regime50|EOD / H2_L2|LIM_VWAP|BAR|all|regime50|TP5_EOD / D001|LIM-0.1%|FIX1.5|move30>=1.5%|regime50|PYR_TRAIL / VWAP2SD_FADE|MKT|BAR|prev_down|both|T60
- 2026-09: H2_L2|LIM_VWAP|BAR|prev_up|both|PYR_EOD / H2_L2|LIM_VWAP|BAR|all|regime50|EOD / H2_L2|LIM_VWAP|BAR|all|regime50|TP5_EOD / H2_L2|LIM_VWAP|BAR|prev_up|both|PYR_TRAIL / H2_L2|LIM_VWAP|BAR|all|regime50|HALF2_BE

## 표본 안 상위 30 (전 기간 합계, 매매 ≥ 100) — 5만 개 중 1등이라 대부분 운. 참고만

| 조합 (진입|체결|손절|필터|방향|청산) | 전체 | 2024-10~25-03 | 앞 | 뒤 |
|---|---|---|---|---|
| FORCE_PB|LIM-0.1%|BAR|ret5_cold|long|PYR_EOD | 106회 · 합계 +178.9R · 평균 +1.687R · 승률 15% · 낙폭 -31.3R · t 0.93 | -19.9R | +168.0R | +30.8R |
| FORCE_PB|LIM-0.1%|BAR|ret5_cold|both|PYR_EOD | 119회 · 합계 +174.4R · 평균 +1.466R · 승률 14% · 낙폭 -29.9R · t 0.90 | -17.2R | +176.6R | +15.0R |
| FORCE_PB|LIM-0.1%|BAR|vix_hi|long|PYR_EOD | 160회 · 합계 +169.4R · 평균 +1.059R · 승률 17% · 낙폭 -40.8R · t 0.87 | -17.2R | +174.7R | +11.9R |
| FORCE_PB|LIM-0.1%|BAR|prev_down|long|PYR_EOD | 172회 · 합계 +165.6R · 평균 +0.963R · 승률 17% · 낙폭 -65.2R · t 0.85 | -17.4R | +152.1R | +30.9R |
| CONNORS_RSI2|MKT|BAR|dow_ex_mon_fri|regime50|PYR_EOD | 240회 · 합계 +159.4R · 평균 +0.664R · 승률 20% · 낙폭 -46.7R · t 1.37 | +54.0R | -34.2R | +139.6R |
| CONNORS_RSI2|MKT|BAR|dow_tue_thu|both|PYR_EOD | 240회 · 합계 +159.4R · 평균 +0.664R · 승률 20% · 낙폭 -46.7R · t 1.37 | +54.0R | -34.2R | +139.6R |
| CONNORS_RSI2|MKT|BAR|dow_ex_mon_fri|both|PYR_EOD | 240회 · 합계 +159.4R · 평균 +0.664R · 승률 20% · 낙폭 -46.7R · t 1.37 | +54.0R | -34.2R | +139.6R |
| CONNORS_RSI2|MKT|BAR|dow_tue_thu|regime50|PYR_EOD | 240회 · 합계 +159.4R · 평균 +0.664R · 승률 20% · 낙폭 -46.7R · t 1.37 | +54.0R | -34.2R | +139.6R |
| FORCE_PB|LIM-0.1%|BAR|prev_down|both|PYR_EOD | 196회 · 합계 +150.0R · 평균 +0.765R · 승률 16% · 낙폭 -62.7R · t 0.77 | -10.2R | +135.6R | +24.6R |
| FORCE_PB|LIM-0.1%|BAR|vix_hi|both|PYR_EOD | 182회 · 합계 +147.5R · 평균 +0.810R · 승률 15% · 낙폭 -52.5R · t 0.76 | -27.7R | +153.0R | +22.3R |
| FORCE_PB|LIM-0.1%|BAR|atr_hi|long|PYR_EOD | 229회 · 합계 +147.1R · 평균 +0.642R · 승률 18% · 낙폭 -77.4R · t 0.75 | -11.9R | +155.8R | +3.2R |
| FORCE_PB|LIM-0.1%|BAR|atr_hi|both|PYR_EOD | 268회 · 합계 +136.5R · 평균 +0.509R · 승률 16% · 낙폭 -72.4R · t 0.69 | -15.7R | +140.6R | +11.7R |
| FORCE_PB|LIM-0.1%|BAR|move30>=1.5%|long|PYR_EOD | 209회 · 합계 +133.7R · 평균 +0.640R · 승률 18% · 낙폭 -60.9R · t 0.70 | -25.2R | +153.7R | +5.2R |
| FORCE_PB|LIM-0.1%|BAR|gap_in_range|long|PYR_EOD | 188회 · 합계 +133.3R · 평균 +0.709R · 승률 20% · 낙폭 -59.6R · t 0.70 | -16.2R | +167.1R | -17.6R |
| FVG_RETRACE|LIM-0.1%|BAR|atr_hi|long|PYR_EOD | 187회 · 합계 +122.2R · 평균 +0.654R · 승률 25% · 낙폭 -47.2R · t 0.93 | -9.8R | +116.2R | +15.8R |
| FVG_RETRACE|LIM-0.1%|BAR|atr_hi|both|PYR_EOD | 249회 · 합계 +122.2R · 평균 +0.491R · 승률 19% · 낙폭 -46.8R · t 0.89 | +25.0R | +97.8R | -0.6R |
| EMA9_20_CROSS|MKT|BAR|vix_hi|both|PYR_EOD | 134회 · 합계 +120.9R · 평균 +0.902R · 승률 14% · 낙폭 -43.4R · t 1.43 | +102.2R | -34.5R | +53.2R |
| VWBF1|MKT|BAR|gap_in_range|regime50|PYR_EOD | 178회 · 합계 +120.7R · 평균 +0.678R · 승률 21% · 낙폭 -43.2R · t 1.60 | +52.5R | +20.4R | +47.7R |
| VWBF1|LIM-0.1%|BAR|gap_in_range|regime50|PYR_EOD | 164회 · 합계 +120.0R · 평균 +0.732R · 승률 21% · 낙폭 -40.0R · t 1.56 | +58.6R | +16.7R | +44.8R |
| CONNORS_RSI2|LIM_VWAP|BAR|dow_ex_mon_fri|regime50|PYR_EOD | 187회 · 합계 +119.5R · 평균 +0.639R · 승률 17% · 낙폭 -33.1R · t 1.07 | +50.4R | -16.1R | +85.3R |
| CONNORS_RSI2|LIM_VWAP|BAR|dow_tue_thu|regime50|PYR_EOD | 187회 · 합계 +119.5R · 평균 +0.639R · 승률 17% · 낙폭 -33.1R · t 1.07 | +50.4R | -16.1R | +85.3R |
| CONNORS_RSI2|LIM_VWAP|BAR|dow_tue_thu|both|PYR_EOD | 187회 · 합계 +119.5R · 평균 +0.639R · 승률 17% · 낙폭 -33.1R · t 1.07 | +50.4R | -16.1R | +85.3R |
| CONNORS_RSI2|LIM_VWAP|BAR|dow_ex_mon_fri|both|PYR_EOD | 187회 · 합계 +119.5R · 평균 +0.639R · 승률 17% · 낙폭 -33.1R · t 1.07 | +50.4R | -16.1R | +85.3R |
| FORCE_PB|LIM-0.1%|BAR|gap>=1%|both|PYR_EOD | 355회 · 합계 +118.2R · 평균 +0.333R · 승률 16% · 낙폭 -102.6R · t 0.59 | -18.3R | +112.7R | +23.8R |
| EMA_RIBBON_FLIP|MKT|BAR|gap_in_range|long|PYR_EOD | 183회 · 합계 +118.1R · 평균 +0.645R · 승률 23% · 낙폭 -39.3R · t 1.39 | +2.9R | +70.1R | +45.1R |
| FVG_RETRACE|LIM-0.1%|BAR|ret5_cold|both|PYR_EOD | 105회 · 합계 +117.7R · 평균 +1.121R · 승률 17% · 낙폭 -23.0R · t 0.90 | +17.6R | +115.2R | -15.1R |
| RED_TO_GREEN|MKT|BAR|all|both|PYR_EOD | 142회 · 합계 +116.0R · 평균 +0.817R · 승률 22% · 낙폭 -39.9R · t 1.36 | +13.6R | -30.7R | +133.0R |
| VWBF1|LIM_VWAP|BAR|gap_in_range|regime50|PYR_EOD | 176회 · 합계 +115.2R · 평균 +0.655R · 승률 21% · 낙폭 -52.4R · t 1.53 | +51.6R | +18.6R | +45.0R |
| CONNORS_RSI2|MKT|BAR|prev_up|regime50|PYR_EOD | 216회 · 합계 +114.2R · 평균 +0.529R · 승률 19% · 낙폭 -68.7R · t 1.12 | -32.3R | -16.0R | +162.5R |
| CONNORS_RSI2|MKT|BAR|prev_up|both|PYR_EOD | 216회 · 합계 +114.2R · 평균 +0.529R · 승률 19% · 낙폭 -68.7R · t 1.12 | -32.3R | -16.0R | +162.5R |

## 부품별 평균 기여 (그 부품을 가진 모든 조합의 매매당 평균 R, 전 기간)

- **진입**: GAP_FADE +0.384 · CAPIT_FADE +0.236 · LEV_REBAL_LATE +0.198 · TURTLE_SOUP +0.150 · PB2 +0.115 · D001 +0.070 · WEDGE_3PUSH +0.070 · PB2_ALLDAY +0.067 · RED_TO_GREEN +0.062 · NOISE +0.061 · MOM60 +0.046 · SQUEEZE +0.036 · PDH_RETEST +0.032 · OUTSIDE_REV +0.016 · OBV_ACCUM +0.000 · DONCHIAN20 -0.000 · NVDA_LAG -0.002 · PSAR_FLIP -0.007 · LIQ_SWEEP -0.008 · HOD -0.009 · VWBF1 -0.011 · FIRST5_DIR -0.015 · PDMID_REJECT -0.018 · CONFL_FADE -0.020 · QQQ_DIV -0.021 · BULL_FLAG -0.024 · LVL_BREAK_RETEST -0.024 · OPEN_BREAK_FAIL -0.025 · VWBF25 -0.026 · MSB -0.028 · OR15_FAIL2 -0.029 · HMA_TURN -0.031 · EMA_STRETCH_FADE -0.032 · ORB30 -0.034 · CONNORS_RSI2 -0.034 · H2_L2 -0.034 · AVBF_PDH2 -0.035 · OR15_FAIL -0.038 · MFI_REV -0.038 · FIRST_BAR -0.038 · SUPERTREND_FLIP -0.038 · CMF_CROSS -0.040 · MACD_HIST_FLIP -0.040 · ENGULF_AFTER_DROP -0.044 · ACD -0.044 · RSI_DIV -0.047 · RSI_PB -0.047 · VWBF15 -0.048 · VWAP_RECLAIM -0.051 · FVG_RETRACE -0.053 · BB20_WALK -0.053 · AVBR_WK15 -0.054 · PIVOT_FADE -0.059 · PDC_RECLAIM_FAIL -0.059 · EMA9_20_CROSS -0.059 · INSIDE_BREAK -0.060 · ABCD -0.060 · PIN_BAR -0.060 · EMA_PB -0.061 · AVBR_PDH15 -0.062 · OPEN_RECLAIM -0.062 · EMA_RIBBON_FLIP -0.064 · VWBF2 -0.065 · FORCE_PB -0.065 · ICHI_TK -0.065 · DRIVE_PB -0.067 · SPRING -0.067 · AVBF_PDH15 -0.073 · VWAP2SD_FADE -0.074 · KELTNER_BREAK -0.075 · NVDA_NEWHIGH -0.075 · VWBR15 -0.076 · STOCH_CROSS -0.077 · BB200_FADE -0.080 · AVBF_WK15 -0.080 · GAPGO -0.085 · VWBR2 -0.086 · NR4_BREAK -0.087 · AVBF_PDL15 -0.094 · DOUBLE_BOT -0.094 · STOCHRSI_CROSS -0.098 · ATR_EXPAND -0.104 · WILLR_REV -0.109 · VOL_SURGE -0.112 · CCI_REV -0.114 · AVBF_WK2 -0.118 · BB20_REENTRY -0.118 · ADX_DI_CROSS -0.123 · VWAP1SD_PB -0.132 · VOL_DRYUP_BREAK -0.148 · VOLSPIKE -0.156 · BB200_WALK -0.160
- **체결**: LIM_VWAP -0.042 · MKT -0.046 · LIM-0.1% -0.056
- **손절**: ATR0.4 -0.022 · FIX2.5 -0.026 · BAR2 -0.044 · BAR3 -0.045 · FIX1.5 -0.048 · BAR -0.096
- **날 필터**: earn_react +0.091 · rvol30>=1.3 -0.002 · ret5_cold -0.016 · ib30_wide -0.025 · move30>=1.5% -0.040 · dow_tue_thu -0.041 · dow_ex_mon_fri -0.041 · atr_hi -0.045 · gap<1% -0.047 · ret5_hot -0.047 · rvol30<1 -0.047 · vix_hi -0.047 · gap_in_range -0.049 · prev_down -0.051 · all -0.052 · prev_up -0.052 · gap>=1% -0.053 · vix_calm -0.055 · gap_out_range -0.055 · not_earn_react -0.059 · atr_lo -0.063 · vix9_fear -0.074 · prev_nr7 -0.096
- **방향**: regime50 -0.039 · both -0.045 · long -0.063
- **청산**: EOD -0.031 · T90 -0.032 · TP5_EOD -0.038 · T60 -0.039 · HALF2_BE -0.041 · TP2_120 -0.042 · TP3_120 -0.043 · BE3 -0.045 · TRAIL_ATR -0.046 · TRAIL_VWAP -0.050 · T30 -0.055 · PYR_TRAIL -0.076 · PYR_EOD -0.087

## 부품별 성적표 (이번 버전 새 부품 — 평균 R · 대표 선택 · 빼기 실험)

| 새 부품 | 조합 수 | 매매당 평균 R | 대표에 뽑힌 달 수 | 그 부품만 뺀 대표 oos 합계 (기준 +0.9R) |
|---|---|---|---|---|
| EMA_RIBBON_FLIP | 16,146 | -0.064R | 6/18 | -21.9R |
| STOCHRSI_CROSS | 16,146 | -0.098R | 0/18 | +0.9R |
| BB20_WALK | 16,146 | -0.053R | 0/18 | +0.9R |
| VOL_DRYUP_BREAK | 16,146 | -0.148R | 0/18 | +0.9R |
| ENGULF_AFTER_DROP | 16,146 | -0.044R | 0/18 | +0.9R |

## 복리 계좌 시뮬레이션 (1,500만 시작 · oos 2025-04-01~ · 같은 크기 R · 비용 포함)

| 규칙 | 1회 위험 2% 최종 | 낙폭 | 1억 도달 | 계좌 3배 최종 | 낙폭 | 1억 도달 |
|---|---|---|---|---|---|---|
| ② (엔진 기준선) | 2,619만 | -11% | - | 4,861만 | -24% | - |
| v17 대표(청산 다른 5개) | 1,248만 | -56% | - | 1,718만 | -61% | - |
| v11 규칙(최소 30) | 1,415만 | -49% | - | 3,007만 | -51% | - |

## 보관함 성적표 (library.md — 재계산 가능한 항목만)

| 보관함 항목 | 최근 1개월 | 최근 3개월 | 최근 6개월 | oos(2025-04~) | 전체 |
|---|---|---|---|---|---|
| ② (PB2 MKT TP3_120) | 4회 +0.9R | 28회 +6.6R | 51회 +17.7R | 124회 +29.8R | 150회 +23.7R |
| FADE_FAMILY (LIQ·WEDGE·SOUP 중립 평균) | 18회 +2.3R | 45회 +10.0R | 86회 +13.2R | 269회 +19.3R | 327회 +18.8R |
| SEL_v11 (최소30·청산중복허용) | 10회 +5.0R | 31회 +8.6R | 67회 +9.7R | 173회 +13.5R | 173회 +13.5R |
| SEL_v8 (v8 부품만·최소8) | 5회 -2.6R | 14회 -17.7R | 26회 -18.8R | 84회 -38.7R | 84회 -38.7R |
| SEL_v12 (청산 다른 5개) | 13회 +3.2R | 39회 +13.9R | 85회 +10.3R | 216회 +0.9R | 216회 +0.9R |
| ★OPEN_BREAK_FAIL 중립(TP3_120) | 9회 -1.7R | 15회 -1.1R | 28회 +1.5R | 130회 +9.4R | 155회 +17.8R |
| ★PDC_RECLAIM_FAIL 중립(TP3_120) | 3회 +0.5R | 8회 +1.5R | 12회 -2.7R | 51회 +0.2R | 66회 -5.0R |
| ★STOCH_CROSS 중립(TP3_120) | 20회 -2.2R | 62회 -8.4R | 125회 -5.3R | 368회 -24.0R | 440회 -27.9R |
| ★CCI_REV 중립(TP3_120) | 21회 -3.9R | 63회 -9.0R | 126회 -25.1R | 370회 -48.7R | 442회 -50.4R |
| ★EMA_STRETCH_FADE 중립(TP3_120) | 12회 +3.4R | 35회 -3.2R | 81회 +0.1R | 255회 -7.1R | 309회 -11.1R |
| ★SUPERTREND_FLIP 중립(TP3_120) | 6회 -0.4R | 10회 +1.0R | 29회 -2.1R | 123회 -2.8R | 150회 -2.8R |
| ★MFI_REV 중립(TP3_120) | 11회 -1.2R | 40회 -2.3R | 80회 +5.7R | 233회 -2.1R | 284회 -3.5R |
| ★ICHI_TK 중립(TP3_120) | 18회 -4.2R | 52회 -13.1R | 98회 -20.1R | 308회 -6.0R | 365회 -14.2R |
| ★MACD_HIST_FLIP 중립(TP3_120) | 20회 -1.7R | 59회 -2.8R | 115회 -3.4R | 339회 +10.7R | 407회 +16.8R |
| ★CMF_CROSS 중립(TP3_120) | 19회 -2.5R | 56회 -0.2R | 107회 +2.5R | 331회 +16.6R | 396회 +9.6R |
| ★NVDA_NEWHIGH 중립(TP3_120) | 10회 -5.7R | 36회 -6.8R | 72회 -7.8R | 194회 -5.5R | 240회 -1.7R |
| ★PDMID_REJECT 중립(TP3_120) | 6회 -0.8R | 15회 +3.1R | 35회 +5.0R | 115회 -6.3R | 138회 -1.8R |

**최근 3개월 1등(★ 제외): SEL_v12 (청산 다른 5개) (+13.9R)** — 고지용, 사용자가 '이번 기간엔 이걸 써 볼까' 판단. h121·h113·h118·h101(tests/ 고정 규칙)·AVWAP_PDL_2SD·SEARCH_REP(search.py)는 별도 도구라 이 표에서 제외, 해당 보고서 참조.
