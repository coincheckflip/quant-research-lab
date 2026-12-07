# 탐색 엔진 v7 — 사용자 차트 설정(VWAP 밴드 · BB200 · 합류) 부품 9개

## 사용자가 결정할 것
없음 (통과 없음). 참고: 토스 차트의 녹색 밴드 k 값(1~2.5 중 무엇인지) 확인이 오면 해당 k 만 따로 볼 수 있다.

**대표 워크포워드(6개월·lcb·5개) vs ②**: 100회 · +29.4R · 낙폭 −23.9R vs ② 124회 · +29.8R · 낙폭 −5.8R → **불통과**(매매 <110, 합계 ≤ ②, 낙폭). 앞 구간 −14.9R(고지). 다양성 선택 줄: 127회 +3.2R.
② 재현 검사: `PB2|MKT|BAR2|all|both|TP3_120` oos 124회 · +29.8R 그대로(OK). 조합 452,088 → 597,402.

## 새 부품 (진입 9개, 1분 기준 밴드를 5분 신호 봉 끝 시점까지만 사용)
VWBF1·1.5·2·2.5 (VWAP±kσ 밴드 터치 후 반대 몸통 마감 → 반전), VWBR1.5·2 (밴드 종가 돌파 후 재터치 지지 → 추종), BB200_FADE (볼린저 200 상한 터치 후 음봉 → 숏), BB200_WALK (상한 위 2봉 연속 → 롱), CONFL_FADE (VWAP+2σ 와 BB200 상한 0.2% 합류 터치 → 숏).
VWAP 가격 = (고+저)/2 · 세션 시작부터 누적 · σ = 같은 가중 표준편차(사용자 차트 설정 추정). BB200 은 전날 마지막 200개 1분 종가로 예열.

## 부품별 성적표 요약 (아래 표 ★ 줄이 전부 — 중립 조합, 고지용)
- 반전(VWBF) 4종: 시장가·마감청산(EOD)에서는 VWBF1 이 전체 +21.2R(앞 +15.4R·뒤 +42.5R·**옛 구간 −27.1R**) 이지만 익절 3%·불타기 조합에선 모두 마이너스 → 청산 방식에 크게 흔들려 신뢰 낮음. k 가 커질수록 표본 급감(2.5σ: 198회)·성적 평평.
- 돌파 후 재터치(VWBR) 2종: 전 조합 마이너스(PYR_EOD −46~−60R) → 밴드 지지 추종은 안 통함. 
- BB200_FADE/WALK: 모두 마이너스. WALK 는 −53R(EOD)로 가장 나쁨 — 상한선 위 마감은 추종이 아니다.
- **CONFL_FADE(합류)**: 82회, 전 3개 조합 합계 ≥ 0(최고 PYR_EOD +10.2R, 평균 +0.142R). 하지만 표본 82회 · 옛 구간 −7~−11R · 앞/뒤 구간이 같은 양수라 한 시기에 몰렸을 수 있음. 후보로 쓰지 않고 탐색(search.py)에 들어가 워크포워드로 평가되게 둔다.
- 결론: 눈으로 본 '밴드가 지지·저항을 잘 한다' 는 단독 규칙으로 ② 에 못 미침. 합류만 더 지켜볼 가치.

## 레벨 터치 통계 (`reports/engine_touch_stats_v7.md`, 전체표는 그 파일)
- 레벨 첫 터치 후 15·30분 레벨 안쪽 이동: BB200 상한 15분 +0.093%(t 1.4, 비용 후 +0.013%), VWAP+2.5σ 15분 +0.104%(130회, t 0.66), 나머지 대부분 비용(0.08%) 이하 · t < 1.5. 하단 밴드는 −2σ·−2.5σ 에서 음수(밴드 아래로 더 간다 = 추종).
- 비교군(무작위 σ 배수 첫 터치): −0.13%(t −2.0). 즉 아무 선이나 닿으면 평균은 추종(더 나아감) 쪽 — 레벨 행이 비교군보다 위인 건 맞지만(+0.0~+0.1%) 비용 후 플러스인 레벨은 거의 없고 t 도 약하다.
- 주의: 비교군에 0.5σ 같은 가까운 선이 섞여 모멘텀 편향이 있고, 같은 날 레벨끼리 겹쳐 독립 표본이 아니다. 눈으로 느낀 '잘 맞는다' 는 이 표로는 확인되지 않음(맞은 터치만 기억하는 착시 가능성).

## 전진 시험
트랙 H·엔진 v6 대표는 v6 보고서와 같음(새 데이터 없음, 2026-10-02 까지).

---
# 탐색 엔진 v7 보고서

조합 597,402개 · 날짜 2024-12-13 ~ 2026-09-22 (443일) · 비용 왕복 0.08% · 지정가는 닿아야 체결 · 하루 1회 · 15:55 청산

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
| ★VWBF1 | BAR2|all|both|TP3_120 | 430 | -18.6R | -0.043R | -5.1R | +14.9R | -20.0R | -13.5R |
| ★VWBF1 | BAR2|all|both|EOD | 430 | +21.2R | +0.049R | +15.4R | +42.5R | -27.1R | +5.8R |
| ★VWBF1 | BAR2|all|both|PYR_EOD | 419 | -35.3R | -0.084R | -23.5R | +26.9R | -50.5R | -11.8R |
| ★VWBF15 | BAR2|all|both|TP3_120 | 429 | -16.9R | -0.039R | -0.2R | +15.8R | -16.0R | -16.7R |
| ★VWBF15 | BAR2|all|both|EOD | 429 | -7.8R | -0.018R | +14.0R | +38.4R | -24.4R | -21.8R |
| ★VWBF15 | BAR2|all|both|PYR_EOD | 413 | -59.2R | -0.143R | -27.6R | +30.5R | -58.1R | -31.6R |
| ★VWBF2 | BAR2|all|both|TP3_120 | 361 | -14.1R | -0.039R | -4.3R | +15.3R | -19.6R | -9.8R |
| ★VWBF2 | BAR2|all|both|EOD | 361 | +3.3R | +0.009R | +14.0R | +35.0R | -21.0R | -10.8R |
| ★VWBF2 | BAR2|all|both|PYR_EOD | 337 | -34.8R | -0.103R | -29.1R | +32.4R | -61.6R | -5.6R |
| ★VWBF25 | BAR2|all|both|TP3_120 | 198 | -3.7R | -0.019R | +0.4R | +2.6R | -2.1R | -4.2R |
| ★VWBF25 | BAR2|all|both|EOD | 198 | -5.6R | -0.028R | +3.3R | +3.4R | -0.1R | -8.9R |
| ★VWBF25 | BAR2|all|both|PYR_EOD | 178 | -25.5R | -0.143R | -17.6R | +3.6R | -21.2R | -7.9R |
| ★VWBR15 | BAR2|all|both|TP3_120 | 386 | -13.1R | -0.034R | -5.9R | +0.5R | -6.4R | -7.3R |
| ★VWBR15 | BAR2|all|both|EOD | 386 | -30.5R | -0.079R | -28.3R | -17.4R | -10.8R | -2.3R |
| ★VWBR15 | BAR2|all|both|PYR_EOD | 342 | -59.6R | -0.174R | -65.7R | -51.4R | -14.3R | +6.1R |
| ★VWBR2 | BAR2|all|both|TP3_120 | 205 | -6.8R | -0.033R | -11.5R | -3.6R | -7.9R | +4.7R |
| ★VWBR2 | BAR2|all|both|EOD | 205 | -23.4R | -0.114R | -28.0R | -30.7R | +2.7R | +4.6R |
| ★VWBR2 | BAR2|all|both|PYR_EOD | 184 | -46.3R | -0.252R | -64.3R | -46.6R | -17.7R | +18.0R |
| ★BB200_FADE | BAR2|all|both|TP3_120 | 281 | -17.6R | -0.062R | -5.4R | +4.2R | -9.6R | -12.2R |
| ★BB200_FADE | BAR2|all|both|EOD | 281 | -8.6R | -0.030R | -6.2R | +10.3R | -16.5R | -2.3R |
| ★BB200_FADE | BAR2|all|both|PYR_EOD | 262 | -16.9R | -0.064R | -4.7R | +36.3R | -41.0R | -12.2R |
| ★BB200_WALK | BAR2|all|both|TP3_120 | 200 | -20.6R | -0.103R | -13.4R | +4.2R | -17.6R | -7.2R |
| ★BB200_WALK | BAR2|all|both|EOD | 200 | -53.0R | -0.265R | -34.1R | -8.1R | -26.0R | -18.8R |
| ★BB200_WALK | BAR2|all|both|PYR_EOD | 178 | -57.8R | -0.325R | -41.7R | -8.0R | -33.7R | -16.1R |
| ★CONFL_FADE | BAR2|all|both|TP3_120 | 82 | -0.1R | -0.002R | +7.1R | +7.1R | +0.1R | -7.3R |
| ★CONFL_FADE | BAR2|all|both|EOD | 82 | +3.9R | +0.048R | +13.0R | +13.2R | -0.2R | -9.0R |
| ★CONFL_FADE | BAR2|all|both|PYR_EOD | 72 | +10.2R | +0.142R | +21.4R | +20.4R | +1.1R | -11.2R |

## 워크포워드 — 매달 직전 성적만 보고 고른 조합의 다음 달 성적 (표본 밖)

| 학습 창 | 점수 | 고르는 수 | oos 전체 | 앞 2025-04~09 | 뒤 2025-10~ |
|---|---|---|---|---|---|
| 3개월 | sum | 1 | 114회 · 합계 -12.2R · 평균 -0.107R · 승률 22% · 낙폭 -29.4R · t -0.43 | 42회 · 합계 -21.0R · 평균 -0.501R · 승률 17% · 낙폭 -26.7R · t -1.60 | 72회 · 합계 +8.8R · 평균 +0.122R · 승률 25% · 낙폭 -20.6R · t 0.35 |
| 3개월 | sum | 5 | 217회 · 합계 +50.3R · 평균 +0.232R · 승률 22% · 낙폭 -63.2R · t 0.83 | 84회 · 합계 -41.5R · 평균 -0.494R · 승률 17% · 낙폭 -46.2R · t -2.23 | 133회 · 합계 +91.9R · 평균 +0.691R · 승률 25% · 낙폭 -24.9R · t 1.60 |
| 3개월 | sum | 20 | 268회 · 합계 +25.8R · 평균 +0.096R · 승률 24% · 낙폭 -43.1R · t 0.48 | 115회 · 합계 -25.1R · 평균 -0.218R · 승률 24% · 낙폭 -36.7R · t -1.03 | 153회 · 합계 +51.0R · 평균 +0.333R · 승률 23% · 낙폭 -24.7R · t 1.06 |
| 3개월 | lcb | 1 | 61회 · 합계 +32.7R · 평균 +0.536R · 승률 34% · 낙폭 -14.7R · t 1.18 | 20회 · 합계 -13.1R · 평균 -0.653R · 승률 20% · 낙폭 -14.7R · t -1.91 | 41회 · 합계 +45.8R · 평균 +1.117R · 승률 41% · 낙폭 -8.5R · t 1.75 |
| 3개월 | lcb | 5 | 133회 · 합계 +18.9R · 평균 +0.142R · 승률 28% · 낙폭 -32.1R · t 0.65 | 52회 · 합계 -31.6R · 평균 -0.609R · 승률 17% · 낙폭 -31.6R · t -3.15 | 81회 · 합계 +50.6R · 평균 +0.624R · 승률 35% · 낙폭 -7.3R · t 1.92 |
| 3개월 | lcb | 20 | 194회 · 합계 +45.2R · 평균 +0.233R · 승률 34% · 낙폭 -23.3R · t 1.27 | 82회 · 합계 -20.8R · 평균 -0.254R · 승률 28% · 낙폭 -23.3R · t -1.38 | 112회 · 합계 +66.0R · 평균 +0.589R · 승률 38% · 낙폭 -11.0R · t 2.07 |
| 6개월 | sum | 1 | 89회 · 합계 -41.6R · 평균 -0.467R · 승률 9% · 낙폭 -50.1R · t -1.27 | 37회 · 합계 -34.9R · 평균 -0.943R · 승률 3% · 낙폭 -39.5R · t -3.09 | 52회 · 합계 -6.7R · 평균 -0.129R · 승률 13% · 낙폭 -27.0R · t -0.22 |
| 6개월 | sum | 5 | 186회 · 합계 +36.0R · 평균 +0.194R · 승률 20% · 낙폭 -42.4R · t 0.61 | 80회 · 합계 -33.5R · 평균 -0.418R · 승률 20% · 낙폭 -42.4R · t -1.79 | 106회 · 합계 +69.5R · 평균 +0.656R · 승률 21% · 낙폭 -27.0R · t 1.24 |
| 6개월 | sum | 20 | 297회 · 합계 -5.6R · 평균 -0.019R · 승률 23% · 낙폭 -52.7R · t -0.09 | 116회 · 합계 -37.0R · 평균 -0.319R · 승률 24% · 낙폭 -52.7R · t -1.51 | 181회 · 합계 +31.4R · 평균 +0.174R · 승률 22% · 낙폭 -35.7R · t 0.58 |
| 6개월 | lcb | 1 | 25회 · 합계 -22.0R · 평균 -0.878R · 승률 12% · 낙폭 -22.7R · t -2.07 | 6회 · 합계 -5.0R · 평균 -0.836R · 승률 17% · 낙폭 -5.0R · t -3.93 | 19회 · 합계 -16.9R · 평균 -0.892R · 승률 11% · 낙폭 -21.1R · t -1.60 |
| 6개월 | lcb | 5 | 100회 · 합계 +29.4R · 평균 +0.294R · 승률 24% · 낙폭 -23.9R · t 0.68 | 36회 · 합계 -14.9R · 평균 -0.415R · 승률 25% · 낙폭 -19.2R · t -1.82 | 64회 · 합계 +44.3R · 평균 +0.692R · 승률 23% · 낙폭 -16.9R · t 1.05 |
| 6개월 | lcb | 20 | 170회 · 합계 +46.0R · 평균 +0.270R · 승률 30% · 낙폭 -33.8R · t 1.04 | 63회 · 합계 -16.5R · 평균 -0.262R · 승률 27% · 낙폭 -23.9R · t -1.49 | 107회 · 합계 +62.5R · 평균 +0.584R · 승률 32% · 낙폭 -12.1R · t 1.48 |
| 12개월 | sum | 1 | 95회 · 합계 -64.2R · 평균 -0.675R · 승률 12% · 낙폭 -69.7R · t -3.23 | 41회 · 합계 -32.3R · 평균 -0.789R · 승률 10% · 낙폭 -41.8R · t -2.59 | 54회 · 합계 -31.8R · 평균 -0.589R · 승률 13% · 낙폭 -32.8R · t -2.05 |
| 12개월 | sum | 5 | 195회 · 합계 -66.4R · 평균 -0.341R · 승률 18% · 낙폭 -72.0R · t -1.72 | 85회 · 합계 -33.5R · 평균 -0.395R · 승률 22% · 낙폭 -43.3R · t -1.80 | 110회 · 합계 -32.9R · 평균 -0.299R · 승률 15% · 낙폭 -52.0R · t -0.97 |
| 12개월 | sum | 20 | 305회 · 합계 -85.7R · 평균 -0.281R · 승률 22% · 낙폭 -97.1R · t -1.82 | 114회 · 합계 -40.9R · 평균 -0.359R · 승률 24% · 낙폭 -55.1R · t -1.69 | 191회 · 합계 -44.8R · 평균 -0.234R · 승률 21% · 낙폭 -53.1R · t -1.11 |
| 12개월 | lcb | 1 | 14회 · 합계 -6.7R · 평균 -0.482R · 승률 14% · 낙폭 -6.7R · t -1.20 | 6회 · 합계 -5.0R · 평균 -0.834R · 승률 17% · 낙폭 -5.0R · t -3.93 | 8회 · 합계 -1.7R · 평균 -0.218R · 승률 12% · 낙폭 -5.1R · t -0.31 |
| 12개월 | lcb | 5 | 62회 · 합계 -30.3R · 평균 -0.488R · 승률 18% · 낙폭 -34.1R · t -2.86 | 29회 · 합계 -11.4R · 평균 -0.394R · 승률 21% · 낙폭 -15.3R · t -1.46 | 33회 · 합계 -18.8R · 평균 -0.571R · 승률 15% · 낙폭 -24.6R · t -2.60 |
| 12개월 | lcb | 20 | 124회 · 합계 -1.6R · 평균 -0.013R · 승률 28% · 낙폭 -26.0R · t -0.07 | 49회 · 합계 -15.1R · 평균 -0.308R · 승률 20% · 낙폭 -22.4R · t -1.43 | 75회 · 합계 +13.5R · 평균 +0.180R · 승률 33% · 낙폭 -18.0R · t 0.67 |

별도 줄 — 다양성 선택(6개월·lcb·진입 다른 5개): oos 127회 · 합계 +3.2R · 평균 +0.026R · 승률 28% · 낙폭 -28.3R · t 0.11 · 앞 38회 · 합계 -7.3R · 평균 -0.191R · 승률 29% · 낙폭 -18.5R · t -0.66 · 뒤 89회 · 합계 +10.5R · 평균 +0.118R · 승률 27% · 낙폭 -18.0R · t 0.38

선택 규칙 18가지를 다 보여 준다(이것도 고르면 착시). 미리 정한 대표값 = **6개월 · lcb · 5개**.

### 대표 워크포워드(6개월·lcb·5개)가 달마다 고른 조합

- 2025-04: SQUEEZE|MKT|BAR|ib30_wide|regime50|PYR_EOD / VWAP1SD_PB|MKT|BAR|atr_lo|regime50|PYR_TRAIL / VOLSPIKE|MKT|BAR|gap>=1%|both|PYR_EOD / OPEN_RECLAIM|MKT|BAR|ret5_hot|regime50|PYR_EOD / SQUEEZE|MKT|BAR|ib30_wide|both|PYR_EOD
- 2025-05: NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / VOLSPIKE|MKT|BAR|gap>=1%|both|T90 / FVG_RETRACE|MKT|BAR|rvol30>=1.3|both|EOD / ORB30|LIM_VWAP|BAR3|atr_lo|both|PYR_TRAIL
- 2025-06: NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / VOL_SURGE|MKT|BAR|gap_in_range|both|PYR_EOD / VOLSPIKE|MKT|BAR|gap_in_range|both|PYR_EOD / VOL_SURGE|MKT|BAR|gap_in_range|regime50|PYR_EOD
- 2025-07: MOM60|LIM-0.1%|FIX1.5|prev_nr7|regime50|PYR_TRAIL / MOM60|MKT|FIX1.5|prev_nr7|regime50|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD / NOISE|MKT|FIX1.5|rvol30>=1.3|both|PYR_EOD / FVG_RETRACE|MKT|BAR|rvol30>=1.3|both|EOD
- 2025-08: MOM60|LIM-0.1%|FIX1.5|prev_nr7|regime50|PYR_TRAIL / MOM60|MKT|FIX1.5|prev_nr7|regime50|PYR_TRAIL / FVG_RETRACE|MKT|BAR|rvol30>=1.3|both|EOD / SQUEEZE|MKT|BAR|ib30_wide|regime50|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|rvol30>=1.3|both|PYR_EOD
- 2025-09: SQUEEZE|LIM-0.1%|BAR|rvol30>=1.3|regime50|PYR_EOD / GAPGO|LIM-0.1%|BAR|prev_down|regime50|T30 / FIRST_BAR|LIM_VWAP|FIX1.5|prev_down|regime50|PYR_TRAIL / VWBF1|MKT|BAR2|rvol30>=1.3|both|EOD / GAPGO|LIM-0.1%|FIX1.5|ret5_cold|regime50|TP5_EOD
- 2025-10: RED_TO_GREEN|MKT|BAR|ret5_cold|both|PYR_TRAIL / NOISE|LIM-0.1%|FIX2.5|vix9_fear|both|PYR_EOD / NOISE|MKT|FIX2.5|vix9_fear|both|PYR_EOD / VWBF15|MKT|BAR|rvol30>=1.3|long|EOD / VWBF15|LIM_VWAP|BAR|rvol30>=1.3|long|EOD
- 2025-11: RED_TO_GREEN|MKT|BAR|vix_hi|both|PYR_TRAIL / RED_TO_GREEN|LIM-0.1%|BAR|vix_hi|both|PYR_EOD / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|TP5_EOD / RED_TO_GREEN|MKT|BAR|vix_hi|both|T30 / VWAP_RECLAIM|MKT|BAR|rvol30>=1.3|long|EOD
- 2025-12: RED_TO_GREEN|MKT|BAR|vix_hi|both|PYR_TRAIL / VWAP_RECLAIM|MKT|BAR|prev_nr7|both|PYR_EOD / INSIDE_BREAK|LIM_VWAP|FIX1.5|ib30_wide|both|PYR_EOD / VWAP_RECLAIM|MKT|FIX1.5|rvol30>=1.3|long|EOD / RED_TO_GREEN|MKT|BAR|vix_hi|both|PYR_EOD
- 2026-01: RED_TO_GREEN|LIM_VWAP|BAR|rvol30<1|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|gap_in_range|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|not_earn_react|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|all|both|PYR_EOD / RED_TO_GREEN|LIM-0.1%|BAR|prev_down|both|PYR_EOD
- 2026-02: RED_TO_GREEN|LIM_VWAP|BAR|rvol30<1|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|gap_in_range|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|all|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|not_earn_react|both|PYR_EOD / RED_TO_GREEN|LIM-0.1%|BAR|prev_down|both|PYR_EOD
- 2026-03: RED_TO_GREEN|LIM_VWAP|BAR|rvol30<1|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|gap_in_range|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|not_earn_react|both|PYR_EOD / RED_TO_GREEN|LIM_VWAP|BAR|all|both|PYR_EOD / RED_TO_GREEN|LIM-0.1%|BAR|prev_down|both|PYR_EOD
- 2026-04: RED_TO_GREEN|LIM-0.1%|BAR|prev_down|both|PYR_EOD / RED_TO_GREEN|LIM-0.1%|BAR|rvol30<1|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|vix_hi|both|PYR_EOD / RED_TO_GREEN|LIM-0.1%|BAR|not_earn_react|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|ret5_cold|both|PYR_EOD
- 2026-05: H2_L2|LIM_VWAP|BAR|move30>=1.5%|regime50|PYR_EOD / RED_TO_GREEN|MKT|BAR|ret5_cold|both|PYR_EOD / H2_L2|LIM_VWAP|BAR|move30>=1.5%|regime50|PYR_TRAIL / H2_L2|LIM_VWAP|BAR|gap_out_range|regime50|PYR_EOD / D001|LIM_VWAP|BAR|rvol30<1|both|PYR_EOD
- 2026-06: H2_L2|LIM_VWAP|BAR|move30>=1.5%|regime50|PYR_EOD / PB2|LIM-0.1%|FIX1.5|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR3|ret5_cold|both|PYR_EOD / PB2|LIM-0.1%|BAR2|ret5_cold|both|PYR_EOD / PB2_ALLDAY|MKT|FIX1.5|ret5_cold|regime50|PYR_EOD
- 2026-07: H2_L2|LIM_VWAP|BAR|move30>=1.5%|regime50|PYR_EOD / H2_L2|LIM_VWAP|BAR|gap_out_range|regime50|PYR_EOD / H2_L2|LIM_VWAP|BAR|prev_up|regime50|PYR_EOD / H2_L2|LIM_VWAP|BAR|move30>=1.5%|regime50|PYR_TRAIL / INSIDE_BREAK|LIM_VWAP|BAR|rvol30>=1.3|both|PYR_TRAIL
- 2026-08: H2_L2|LIM_VWAP|BAR|prev_up|regime50|PYR_EOD / H2_L2|LIM_VWAP|BAR|gap_out_range|regime50|PYR_EOD / H2_L2|LIM_VWAP|BAR|rvol30<1|regime50|PYR_EOD / INSIDE_BREAK|LIM_VWAP|BAR|rvol30>=1.3|both|PYR_TRAIL / H2_L2|LIM_VWAP|BAR|move30>=1.5%|regime50|PYR_EOD
- 2026-09: H2_L2|LIM_VWAP|BAR|prev_up|regime50|PYR_EOD / H2_L2|LIM_VWAP|BAR|rvol30<1|regime50|PYR_EOD / H2_L2|LIM_VWAP|BAR|vix_hi|regime50|PYR_EOD / MOM60|LIM_VWAP|FIX1.5|gap_out_range|long|PYR_EOD / H2_L2|LIM_VWAP|BAR|gap_out_range|regime50|PYR_EOD

## 표본 안 상위 30 (전 기간 합계, 매매 ≥ 100) — 5만 개 중 1등이라 대부분 운. 참고만

| 조합 (진입|체결|손절|필터|방향|청산) | 전체 | 2024-10~25-03 | 앞 | 뒤 |
|---|---|---|---|---|
| FVG_RETRACE|LIM-0.1%|BAR|atr_hi|long|PYR_EOD | 187회 · 합계 +122.2R · 평균 +0.654R · 승률 25% · 낙폭 -47.2R · t 0.93 | -9.8R | +116.2R | +15.8R |
| FVG_RETRACE|LIM-0.1%|BAR|atr_hi|both|PYR_EOD | 249회 · 합계 +122.2R · 평균 +0.491R · 승률 19% · 낙폭 -46.8R · t 0.89 | +25.0R | +97.8R | -0.6R |
| VWBF1|MKT|BAR|gap_in_range|regime50|PYR_EOD | 178회 · 합계 +120.7R · 평균 +0.678R · 승률 21% · 낙폭 -43.2R · t 1.60 | +52.5R | +20.4R | +47.7R |
| VWBF1|LIM-0.1%|BAR|gap_in_range|regime50|PYR_EOD | 164회 · 합계 +120.0R · 평균 +0.732R · 승률 21% · 낙폭 -40.0R · t 1.56 | +58.6R | +16.7R | +44.8R |
| FVG_RETRACE|LIM-0.1%|BAR|ret5_cold|both|PYR_EOD | 105회 · 합계 +117.7R · 평균 +1.121R · 승률 17% · 낙폭 -23.0R · t 0.90 | +17.6R | +115.2R | -15.1R |
| RED_TO_GREEN|MKT|BAR|all|both|PYR_EOD | 142회 · 합계 +116.0R · 평균 +0.817R · 승률 22% · 낙폭 -39.9R · t 1.36 | +13.6R | -30.7R | +133.0R |
| VWBF1|LIM_VWAP|BAR|gap_in_range|regime50|PYR_EOD | 176회 · 합계 +115.2R · 평균 +0.655R · 승률 21% · 낙폭 -52.4R · t 1.53 | +51.6R | +18.6R | +45.0R |
| FVG_RETRACE|LIM-0.1%|BAR|prev_down|long|PYR_EOD | 125회 · 합계 +113.7R · 평균 +0.910R · 승률 22% · 낙폭 -32.7R · t 0.87 | -0.4R | +124.2R | -10.1R |
| FVG_RETRACE|LIM-0.1%|BAR|gap_in_range|long|PYR_EOD | 152회 · 합계 +109.0R · 평균 +0.717R · 승률 26% · 낙폭 -28.2R · t 0.83 | -10.0R | +116.9R | +2.1R |
| RED_TO_GREEN|LIM-0.1%|BAR|not_earn_react|both|PYR_EOD | 123회 · 합계 +108.3R · 평균 +0.881R · 승률 20% · 낙폭 -38.8R · t 1.25 | +11.9R | -29.9R | +126.4R |
| RED_TO_GREEN|LIM-0.1%|BAR|all|both|PYR_EOD | 130회 · 합계 +107.4R · 평균 +0.826R · 승률 19% · 낙폭 -44.0R · t 1.24 | +18.8R | -34.3R | +123.0R |
| FVG_RETRACE|MKT|BAR|prev_down|long|PYR_EOD | 146회 · 합계 +104.1R · 평균 +0.713R · 승률 22% · 낙폭 -26.7R · t 0.90 | +2.8R | +99.6R | +1.7R |
| RED_TO_GREEN|MKT|BAR|rvol30<1|both|PYR_EOD | 103회 · 합계 +103.9R · 평균 +1.009R · 승률 27% · 낙폭 -25.7R · t 1.33 | +24.7R | -23.5R | +102.8R |
| FVG_RETRACE|MKT|BAR|atr_hi|long|PYR_EOD | 212회 · 합계 +101.3R · 평균 +0.478R · 승률 25% · 낙폭 -40.5R · t 0.87 | -16.5R | +94.9R | +23.0R |
| RED_TO_GREEN|MKT|BAR|not_earn_react|both|PYR_EOD | 134회 · 합계 +96.1R · 평균 +0.717R · 승률 22% · 낙폭 -35.2R · t 1.17 | +7.6R | -26.7R | +115.2R |
| FVG_RETRACE|LIM-0.1%|BAR|vix_hi|both|PYR_EOD | 163회 · 합계 +94.1R · 평균 +0.577R · 승률 15% · 낙폭 -41.9R · t 0.70 | +13.4R | +93.9R | -13.2R |
| VWBF1|MKT|BAR|dow_tue_thu|both|PYR_EOD | 269회 · 합계 +91.7R · 평균 +0.341R · 승률 19% · 낙폭 -53.5R · t 1.21 | +25.1R | +64.0R | +2.7R |
| VWBF1|MKT|BAR|dow_ex_mon_fri|both|PYR_EOD | 269회 · 합계 +91.7R · 평균 +0.341R · 승률 19% · 낙폭 -53.5R · t 1.21 | +25.1R | +64.0R | +2.7R |
| FVG_RETRACE|LIM-0.1%|BAR|dow_ex_mon_fri|long|PYR_EOD | 178회 · 합계 +90.9R · 평균 +0.511R · 승률 21% · 낙폭 -35.2R · t 0.69 | -23.8R | +105.4R | +9.2R |
| FVG_RETRACE|LIM-0.1%|BAR|dow_tue_thu|long|PYR_EOD | 178회 · 합계 +90.9R · 평균 +0.511R · 승률 21% · 낙폭 -35.2R · t 0.69 | -23.8R | +105.4R | +9.2R |
| FVG_RETRACE|MKT|BAR|dow_ex_mon_fri|long|PYR_EOD | 211회 · 합계 +90.4R · 평균 +0.429R · 승률 23% · 낙폭 -36.2R · t 0.77 | -16.7R | +89.5R | +17.7R |
| FVG_RETRACE|MKT|BAR|dow_tue_thu|long|PYR_EOD | 211회 · 합계 +90.4R · 평균 +0.429R · 승률 23% · 낙폭 -36.2R · t 0.77 | -16.7R | +89.5R | +17.7R |
| FVG_RETRACE|MKT|BAR|gap_in_range|long|PYR_EOD | 170회 · 합계 +89.1R · 평균 +0.524R · 승률 25% · 낙폭 -30.3R · t 0.77 | -6.5R | +89.2R | +6.3R |
| FVG_RETRACE|LIM-0.1%|BAR|move30>=1.5%|both|PYR_EOD | 223회 · 합계 +89.0R · 평균 +0.399R · 승률 17% · 낙폭 -57.2R · t 0.65 | +24.8R | +84.2R | -20.1R |
| FVG_RETRACE|MKT|BAR|ret5_cold|both|EOD | 113회 · 합계 +88.8R · 평균 +0.786R · 승률 30% · 낙폭 -11.6R · t 1.37 | +18.5R | +66.6R | +3.7R |
| FVG_RETRACE|MKT|BAR|ret5_cold|both|PYR_EOD | 113회 · 합계 +86.9R · 평균 +0.769R · 승률 16% · 낙폭 -29.2R · t 0.76 | -14.2R | +102.7R | -1.6R |
| VWBF1|LIM_VWAP|FIX1.5|dow_tue_thu|both|PYR_EOD | 269회 · 합계 +86.7R · 평균 +0.322R · 승률 22% · 낙폭 -33.8R · t 1.40 | -7.5R | +45.2R | +49.0R |
| VWBF1|LIM_VWAP|FIX1.5|dow_ex_mon_fri|both|PYR_EOD | 269회 · 합계 +86.7R · 평균 +0.322R · 승률 22% · 낙폭 -33.8R · t 1.40 | -7.5R | +45.2R | +49.0R |
| FVG_RETRACE|LIM-0.1%|BAR|vix_hi|long|PYR_EOD | 125회 · 합계 +86.1R · 평균 +0.689R · 승률 19% · 낙폭 -46.0R · t 0.66 | -3.6R | +113.9R | -24.1R |
| VWBF1|MKT|BAR|rvol30<1|regime50|PYR_EOD | 209회 · 합계 +85.9R · 평균 +0.411R · 승률 21% · 낙폭 -45.6R · t 1.19 | +47.8R | +1.2R | +37.0R |

## 부품별 평균 기여 (그 부품을 가진 모든 조합의 매매당 평균 R, 전 기간)

- **진입**: CAPIT_FADE +0.236 · PB2 +0.115 · D001 +0.070 · PB2_ALLDAY +0.067 · RED_TO_GREEN +0.062 · NOISE +0.061 · MOM60 +0.046 · SQUEEZE +0.036 · PDH_RETEST +0.032 · HOD -0.009 · VWBF1 -0.011 · FIRST5_DIR -0.015 · CONFL_FADE -0.020 · VWBF25 -0.026 · OR15_FAIL2 -0.029 · ORB30 -0.034 · H2_L2 -0.034 · OR15_FAIL -0.038 · FIRST_BAR -0.038 · RSI_PB -0.047 · VWBF15 -0.048 · VWAP_RECLAIM -0.051 · FVG_RETRACE -0.053 · INSIDE_BREAK -0.060 · EMA_PB -0.061 · OPEN_RECLAIM -0.062 · VWBF2 -0.065 · DRIVE_PB -0.067 · VWAP2SD_FADE -0.074 · VWBR15 -0.076 · BB200_FADE -0.080 · GAPGO -0.085 · VWBR2 -0.086 · VOL_SURGE -0.112 · VWAP1SD_PB -0.132 · VOLSPIKE -0.156 · BB200_WALK -0.160
- **체결**: LIM_VWAP -0.029 · MKT -0.034 · LIM-0.1% -0.043
- **손절**: ATR0.4 -0.010 · FIX2.5 -0.014 · BAR3 -0.033 · BAR2 -0.033 · FIX1.5 -0.037 · BAR -0.083
- **날 필터**: earn_react +0.055 · ib30_wide -0.001 · rvol30>=1.3 -0.010 · ret5_cold -0.010 · move30>=1.5% -0.023 · vix_calm -0.026 · rvol30<1 -0.027 · dow_tue_thu -0.027 · dow_ex_mon_fri -0.027 · gap<1% -0.031 · prev_down -0.032 · ret5_hot -0.036 · atr_lo -0.041 · gap_out_range -0.041 · all -0.041 · gap_in_range -0.042 · atr_hi -0.042 · gap>=1% -0.044 · not_earn_react -0.047 · vix9_fear -0.048 · prev_up -0.049 · prev_nr7 -0.063 · vix_hi -0.064
- **방향**: regime50 -0.015 · both -0.034 · long -0.060
- **청산**: T90 -0.006 · T60 -0.014 · TP3_120 -0.020 · TP2_120 -0.023 · EOD -0.027 · TRAIL_ATR -0.033 · TP5_EOD -0.033 · BE3 -0.034 · HALF2_BE -0.037 · T30 -0.040 · TRAIL_VWAP -0.043 · PYR_TRAIL -0.069 · PYR_EOD -0.090
