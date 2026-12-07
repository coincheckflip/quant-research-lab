# 탐색 엔진 v12 — 새 진입 4개 + 대표 선택 규칙 변경(청산 다른 5개, 사전 등록)

## 사용자가 결정할 것
없음 (통과 없음). 참고: 선택 규칙을 바꿔 가며 개선을 노리는 방식은 v12 에서 오히려 악화됨 — 다음엔 규칙 변경을 멈추고 v11 규칙(최소 매매 30, 청산 중복 허용)을 대표로 되돌리길 권한다(사용자 확인 필요, 아래).

**대표 워크포워드 vs ②** (v12 규칙: 6개월 · lcb · 최소 매매 30 · 서로 다른 청산 5개): **209회 · −4.7R · 낙폭 −37.3R** vs ② 124회 · +29.8R · 낙폭 −5.8R → **불통과**. 앞 −20.9R · 뒤 +16.2R(고지).
참고: v11 규칙(청산 중복 허용) **156회 · +23.7R · 낙폭 −21.8R** · v10 까지 규칙(최소 매매 8) 102회 +12.0R. → 청산 다양화는 좋아지지 않고 나빠짐(−4.7R). 가장 나은 선택 규칙은 v11 의 '최소 매매 30' 이었다(이 선택도 ② 는 못 이김). 사전 등록 원칙대로 v12 대표는 −4.7R 로 기록한다.
② 재현: `PB2|MKT|BAR2|all|both|TP3_120` oos 124회 · +29.8R 그대로(OK). 조합 952,614 → 1,017,198.

## 새 부품 (진입 4개)
CONNORS_RSI2(래리 코너스: 5분 RSI(2)<5 & 50일선 위 날 롱 / >95 & 아래 날 숏) · NR4_BREAK(토비 크레이블 NR4+인사이드 돌파) · KELTNER_BREAK(EMA20±2ATR 밖 마감) · DONCHIAN20(터틀 20봉 돌파).

## 부품별 성적표 요약 (표 ★ 줄 전체 참조 — 중립 조합, 고지용)
- **CONNORS_RSI2**: EOD +31.7R(380회) · PYR_EOD +43.1R(204회, 평균 +0.21R) 이지만 TP3 −15.7R. 앞 구간 −37R 대(EOD −37.1R · PYR −33.5R) vs 뒤 구간 +58R·+67.5R, 옛 구간 +9~+10R → 시기에 따라 부호가 반대(상승장 뒤 구간에 쏠림). 50일선 위/아래 날 방향 제한이 내장돼 있고 청산 의존 → 후보로 보지 않음(고지).
- NR4_BREAK · KELTNER_BREAK: 전 조합 마이너스(Keltner PYR −59R). 추종(돌파) 계열 부정적 — v7~v12 누적에서 '돌파 추종/지지 후 추종'은 계속 마이너스. DONCHIAN20: 거의 0(−1~−10R).
- 누적(고지, 사후 착시 위험 높음): 일관성 있었던 건 '실패 돌파·과열 반전'(LIQ_SWEEP v9, WEDGE_3PUSH v10, TURTLE_SOUP v11)과 평균 회귀(CONNORS 는 시기 의존). 순수 돌파 추종·밴드/레벨 지지 추종은 부정.

## 전진 시험
새 데이터 없음(2026-10-02 까지) — v6 보고서와 동일.

---
# 탐색 엔진 v12 보고서

조합 1,017,198개 · 날짜 2024-12-13 ~ 2026-09-22 (443일) · 비용 왕복 0.08% · 지정가는 닿아야 체결 · 하루 1회 · 15:55 청산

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
| ★CONNORS_RSI2 | BAR2|all|both|TP3_120 | 380 | -15.7R | -0.041R | -15.2R | -26.6R | +11.3R | -0.5R |
| ★CONNORS_RSI2 | BAR2|all|both|EOD | 380 | +31.7R | +0.083R | +21.0R | -37.1R | +58.0R | +10.7R |
| ★CONNORS_RSI2 | BAR2|all|both|PYR_EOD | 204 | +43.1R | +0.211R | +34.0R | -33.5R | +67.5R | +9.1R |
| ★NR4_BREAK | BAR2|all|both|TP3_120 | 406 | -43.9R | -0.108R | -35.5R | -14.2R | -21.3R | -8.4R |
| ★NR4_BREAK | BAR2|all|both|EOD | 406 | -12.7R | -0.031R | -35.4R | -21.0R | -14.4R | +22.7R |
| ★NR4_BREAK | BAR2|all|both|PYR_EOD | 383 | -46.2R | -0.121R | -61.2R | -34.3R | -26.9R | +15.0R |
| ★KELTNER_BREAK | BAR2|all|both|TP3_120 | 346 | -8.9R | -0.026R | -2.5R | -9.8R | +7.3R | -6.3R |
| ★KELTNER_BREAK | BAR2|all|both|EOD | 346 | -50.8R | -0.147R | -46.0R | -35.4R | -10.6R | -4.8R |
| ★KELTNER_BREAK | BAR2|all|both|PYR_EOD | 317 | -59.1R | -0.186R | -57.4R | -44.3R | -13.1R | -1.7R |
| ★DONCHIAN20 | BAR2|all|both|TP3_120 | 232 | -1.0R | -0.004R | +0.6R | +3.8R | -3.2R | -1.6R |
| ★DONCHIAN20 | BAR2|all|both|EOD | 232 | -5.1R | -0.022R | -7.6R | +2.5R | -10.1R | +2.4R |
| ★DONCHIAN20 | BAR2|all|both|PYR_EOD | 210 | -10.0R | -0.048R | -3.6R | -1.8R | -1.8R | -6.4R |

## 워크포워드 — 매달 직전 성적만 보고 고른 조합의 다음 달 성적 (표본 밖)

| 학습 창 | 점수 | 고르는 수 | oos 전체 | 앞 2025-04~09 | 뒤 2025-10~ |
|---|---|---|---|---|---|
| 3개월 | sum | 1 | 117회 · 합계 -12.2R · 평균 -0.105R · 승률 21% · 낙폭 -30.1R · t -0.38 | 40회 · 합계 -15.5R · 평균 -0.387R · 승률 18% · 낙폭 -21.8R · t -0.77 | 77회 · 합계 +3.3R · 평균 +0.042R · 승률 23% · 낙폭 -20.6R · t 0.13 |
| 3개월 | sum | 5 | 220회 · 합계 +20.2R · 평균 +0.092R · 승률 22% · 낙폭 -47.3R · t 0.37 | 82회 · 합계 -30.3R · 평균 -0.370R · 승률 17% · 낙폭 -34.1R · t -1.26 | 138회 · 합계 +50.5R · 평균 +0.366R · 승률 25% · 낙폭 -24.9R · t 1.04 |
| 3개월 | sum | 20 | 284회 · 합계 -18.0R · 평균 -0.063R · 승률 22% · 낙폭 -74.1R · t -0.33 | 115회 · 합계 -57.4R · 평균 -0.499R · 승률 21% · 낙폭 -57.4R · t -3.16 | 169회 · 합계 +39.4R · 평균 +0.233R · 승률 23% · 낙폭 -24.3R · t 0.76 |
| 3개월 | lcb | 1 | 74회 · 합계 +20.0R · 평균 +0.270R · 승률 28% · 낙폭 -25.3R · t 0.71 | 31회 · 합계 -23.6R · 평균 -0.761R · 승률 13% · 낙폭 -25.3R · t -3.28 | 43회 · 합계 +43.6R · 평균 +1.014R · 승률 40% · 낙폭 -8.5R · t 1.66 |
| 3개월 | lcb | 5 | 136회 · 합계 +0.3R · 평균 +0.002R · 승률 24% · 낙폭 -41.2R · t 0.01 | 53회 · 합계 -40.7R · 평균 -0.769R · 승률 11% · 낙폭 -40.7R · t -6.23 | 83회 · 합계 +41.0R · 평균 +0.494R · 승률 33% · 낙폭 -12.9R · t 1.61 |
| 3개월 | lcb | 20 | 204회 · 합계 -10.6R · 평균 -0.052R · 승률 27% · 낙폭 -43.6R · t -0.35 | 78회 · 합계 -42.0R · 평균 -0.538R · 승률 21% · 낙폭 -42.3R · t -4.60 | 126회 · 합계 +31.4R · 평균 +0.250R · 승률 32% · 낙폭 -14.9R · t 1.11 |
| 6개월 | sum | 1 | 79회 · 합계 -56.7R · 평균 -0.717R · 승률 6% · 낙폭 -57.0R · t -1.95 | 30회 · 합계 -36.0R · 평균 -1.200R · 승률 0% · 낙폭 -36.0R · t -14.96 | 49회 · 합계 -20.6R · 평균 -0.421R · 승률 10% · 낙폭 -41.0R · t -0.71 |
| 6개월 | sum | 5 | 197회 · 합계 +2.9R · 평균 +0.015R · 승률 18% · 낙폭 -37.9R · t 0.05 | 72회 · 합계 -33.5R · 평균 -0.466R · 승률 21% · 낙폭 -37.9R · t -2.18 | 125회 · 합계 +36.4R · 평균 +0.291R · 승률 17% · 낙폭 -36.4R · t 0.66 |
| 6개월 | sum | 20 | 289회 · 합계 +12.2R · 평균 +0.042R · 승률 24% · 낙폭 -56.9R · t 0.21 | 116회 · 합계 -52.5R · 평균 -0.453R · 승률 24% · 낙폭 -56.9R · t -3.00 | 173회 · 합계 +64.8R · 평균 +0.374R · 승률 24% · 낙폭 -36.3R · t 1.15 |
| 6개월 | lcb | 1 | 32회 · 합계 -23.7R · 평균 -0.740R · 승률 12% · 낙폭 -25.1R · t -2.18 | 12회 · 합계 -2.0R · 평균 -0.166R · 승률 17% · 낙폭 -6.8R · t -0.24 | 20회 · 합계 -21.7R · 평균 -1.084R · 승률 10% · 낙폭 -22.5R · t -3.25 |
| 6개월 | lcb | 5 | 102회 · 합계 +12.0R · 평균 +0.117R · 승률 25% · 낙폭 -26.9R · t 0.31 | 39회 · 합계 -19.6R · 평균 -0.503R · 승률 26% · 낙폭 -22.7R · t -2.38 | 63회 · 합계 +31.6R · 평균 +0.502R · 승률 24% · 낙폭 -20.7R · t 0.83 |
| 6개월 | lcb | 20 | 183회 · 합계 +21.6R · 평균 +0.118R · 승률 28% · 낙폭 -29.7R · t 0.50 | 70회 · 합계 -16.3R · 평균 -0.233R · 승률 31% · 낙폭 -22.7R · t -1.48 | 113회 · 합계 +37.9R · 평균 +0.335R · 승률 27% · 낙폭 -20.9R · t 0.91 |
| 12개월 | sum | 1 | 115회 · 합계 -68.6R · 평균 -0.596R · 승률 10% · 낙폭 -90.2R · t -2.46 | 34회 · 합계 -33.5R · 평균 -0.984R · 승률 9% · 낙폭 -38.3R · t -5.44 | 81회 · 합계 -35.1R · 평균 -0.434R · 승률 11% · 낙폭 -56.8R · t -1.29 |
| 12개월 | sum | 5 | 217회 · 합계 -29.0R · 평균 -0.134R · 승률 18% · 낙폭 -83.7R · t -0.55 | 77회 · 합계 -33.6R · 평균 -0.437R · 승률 23% · 낙폭 -38.8R · t -2.19 | 140회 · 합계 +4.6R · 평균 +0.033R · 승률 14% · 낙폭 -68.3R · t 0.09 |
| 12개월 | sum | 20 | 326회 · 합계 -31.2R · 평균 -0.096R · 승률 22% · 낙폭 -79.0R · t -0.53 | 114회 · 합계 -56.5R · 평균 -0.496R · 승률 24% · 낙폭 -59.3R · t -3.30 | 212회 · 합계 +25.3R · 평균 +0.119R · 승률 22% · 낙폭 -32.4R · t 0.45 |
| 12개월 | lcb | 1 | 18회 · 합계 -2.3R · 평균 -0.128R · 승률 22% · 낙폭 -11.7R · t -0.32 | 10회 · 합계 -8.6R · 평균 -0.864R · 승률 10% · 낙폭 -8.6R · t -6.69 | 8회 · 합계 +6.3R · 평균 +0.793R · 승률 38% · 낙폭 -3.0R · t 0.99 |
| 12개월 | lcb | 5 | 53회 · 합계 -23.3R · 평균 -0.440R · 승률 23% · 낙폭 -33.2R · t -2.38 | 33회 · 합계 -20.3R · 평균 -0.615R · 승률 21% · 낙폭 -23.4R · t -2.98 | 20회 · 합계 -3.0R · 평균 -0.152R · 승률 25% · 낙폭 -9.8R · t -0.43 |
| 12개월 | lcb | 20 | 106회 · 합계 -19.8R · 평균 -0.187R · 승률 25% · 낙폭 -36.6R · t -1.11 | 53회 · 합계 -21.0R · 평균 -0.396R · 승률 25% · 낙폭 -24.5R · t -2.31 | 53회 · 합계 +1.2R · 평균 +0.023R · 승률 26% · 낙폭 -14.8R · t 0.08 |

별도 줄 — 다양성 선택(6개월·lcb·진입 다른 5개): oos 125회 · 합계 -13.7R · 평균 -0.110R · 승률 25% · 낙폭 -29.8R · t -0.50 · 앞 41회 · 합계 -12.8R · 평균 -0.311R · 승률 32% · 낙폭 -20.7R · t -1.41 · 뒤 84회 · 합계 -1.0R · 평균 -0.011R · 승률 21% · 낙폭 -29.8R · t -0.04

**대표(v12 사전 등록: 6개월 · lcb · 최소 매매 30 · 서로 다른 청산 5개)**: oos 209회 · 합계 -4.7R · 평균 -0.022R · 승률 27% · 낙폭 -37.3R · t -0.16 · 앞 82회 · 합계 -20.9R · 평균 -0.254R · 승률 22% · 낙폭 -25.1R · t -1.50 · 뒤 127회 · 합계 +16.2R · 평균 +0.127R · 승률 31% · 낙폭 -13.0R · t 0.61
참고(v11 대표, 청산 중복 허용): oos 156회 · 합계 +23.7R · 평균 +0.152R · 승률 26% · 낙폭 -21.8R · t 0.60
참고(v10 까지 대표, 최소 매매 8): oos 102회 · 합계 +12.0R · 평균 +0.117R · 승률 25% · 낙폭 -26.9R · t 0.31

선택 규칙 18가지를 다 보여 준다(이것도 고르면 착시). 미리 정한 대표값 = **6개월 · lcb · 최소 매매 30 · 서로 다른 청산 5개** (queue_i.md 사전 등록).

### 대표 워크포워드(6개월·lcb·최소 매매 30·청산 다른 5개)가 달마다 고른 조합

- 2025-04: EMA9_20_CROSS|MKT|BAR|vix_hi|both|PYR_EOD / SQUEEZE|MKT|BAR|move30>=1.5%|both|EOD / SQUEEZE|MKT|BAR|move30>=1.5%|both|PYR_TRAIL / SQUEEZE|MKT|BAR|vix_hi|both|T90 / SQUEEZE|MKT|BAR|move30>=1.5%|both|HALF2_BE
- 2025-05: NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_EOD / SQUEEZE|MKT|BAR|vix_hi|regime50|T60 / FVG_RETRACE|MKT|BAR|vix_hi|both|EOD / SQUEEZE|MKT|BAR|gap>=1%|regime50|T90
- 2025-06: NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / EMA9_20_CROSS|MKT|BAR|ret5_cold|both|PYR_EOD / HOD|LIM-0.1%|BAR|gap>=1%|regime50|T90 / OUTSIDE_REV|LIM_VWAP|BAR|all|both|EOD / SQUEEZE|MKT|BAR|vix_hi|regime50|T60
- 2025-07: NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / AVBF_PDH2|LIM-0.1%|BAR|move30>=1.5%|both|PYR_EOD / FVG_RETRACE|MKT|BAR|ret5_cold|both|TRAIL_VWAP / FVG_RETRACE|MKT|BAR|ret5_cold|both|EOD / SQUEEZE|MKT|FIX1.5|move30>=1.5%|both|T60
- 2025-08: AVBF_PDH2|LIM-0.1%|BAR|move30>=1.5%|both|PYR_EOD / NOISE|LIM-0.1%|FIX1.5|atr_lo|both|PYR_TRAIL / FVG_RETRACE|MKT|BAR|vix_hi|both|EOD / FVG_RETRACE|MKT|BAR|ret5_cold|both|TRAIL_VWAP / AVBF_WK15|MKT|BAR|ret5_hot|both|TP5_EOD
- 2025-09: AVBF_PDH2|LIM-0.1%|BAR|prev_up|both|PYR_EOD / VWBF1|MKT|BAR2|vix_hi|both|EOD / VWBF1|LIM_VWAP|BAR|vix_hi|both|BE3 / VWBF15|LIM_VWAP|BAR|vix_hi|both|PYR_TRAIL / AVBF_WK15|MKT|BAR|ret5_hot|both|TP5_EOD
- 2025-10: AVBF_PDH2|LIM-0.1%|BAR|prev_up|both|PYR_EOD / AVBF_PDH2|LIM_VWAP|BAR3|dow_ex_mon_fri|both|EOD / AVBF_PDH2|LIM_VWAP|BAR3|dow_tue_thu|both|TP5_EOD / AVBF_PDH2|LIM_VWAP|FIX1.5|dow_tue_thu|both|HALF2_BE / AVBF_PDH2|LIM-0.1%|BAR3|prev_up|both|PYR_TRAIL
- 2025-11: WEDGE_3PUSH|LIM_VWAP|BAR|gap_out_range|both|PYR_EOD / WEDGE_3PUSH|LIM_VWAP|BAR|gap_out_range|both|TP5_EOD / WEDGE_3PUSH|LIM_VWAP|BAR|gap>=1%|both|PYR_TRAIL / RED_TO_GREEN|MKT|BAR|rvol30<1|both|T30 / WEDGE_3PUSH|LIM_VWAP|BAR|gap_out_range|both|EOD
- 2025-12: AVBR_WK15|LIM-0.1%|BAR|prev_down|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|T30 / WEDGE_3PUSH|LIM_VWAP|BAR|gap_out_range|both|TP5_EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|PYR_TRAIL / EMA9_20_CROSS|MKT|FIX1.5|vix_hi|both|TP3_120
- 2026-01: RED_TO_GREEN|LIM-0.1%|BAR|rvol30<1|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|PYR_TRAIL / SQUEEZE|LIM-0.1%|BAR|dow_ex_mon_fri|long|TP5_EOD / SQUEEZE|LIM-0.1%|BAR|dow_tue_thu|long|EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|TRAIL_ATR
- 2026-02: RED_TO_GREEN|MKT|BAR|all|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|PYR_TRAIL / RED_TO_GREEN|MKT|BAR|rvol30<1|both|TRAIL_ATR / RED_TO_GREEN|MKT|BAR|all|both|EOD / RED_TO_GREEN|MKT|BAR|rvol30<1|both|T90
- 2026-03: RED_TO_GREEN|MKT|BAR|all|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|all|both|PYR_TRAIL / RED_TO_GREEN|MKT|BAR|all|both|EOD / RED_TO_GREEN|MKT|BAR|all|both|HALF2_BE / RED_TO_GREEN|MKT|BAR|all|both|T90
- 2026-04: RED_TO_GREEN|MKT|BAR|all|both|PYR_EOD / RED_TO_GREEN|MKT|BAR|all|both|EOD / AVBR_PDH15|LIM-0.1%|BAR|rvol30<1|both|TP5_EOD / D001|LIM-0.1%|BAR2|gap_in_range|both|HALF2_BE / RED_TO_GREEN|MKT|BAR|all|both|TRAIL_VWAP
- 2026-05: H2_L2|LIM_VWAP|BAR|all|regime50|PYR_EOD / H2_L2|LIM_VWAP|BAR|atr_hi|regime50|PYR_TRAIL / H2_L2|LIM_VWAP|BAR|move30>=1.5%|both|EOD / MSB|LIM-0.1%|BAR2|ib30_wide|both|TP5_EOD / DONCHIAN20|MKT|FIX1.5|ib30_wide|long|TP3_120
- 2026-06: H2_L2|LIM_VWAP|BAR|all|regime50|PYR_EOD / D001|LIM-0.1%|FIX1.5|gap>=1%|regime50|PYR_TRAIL / SQUEEZE|MKT|BAR|ib30_wide|both|T90 / D001|LIM-0.1%|FIX1.5|gap>=1%|regime50|EOD / SQUEEZE|MKT|BAR|ib30_wide|both|T60
- 2026-07: H2_L2|LIM_VWAP|BAR|all|regime50|PYR_EOD / H2_L2|LIM-0.1%|BAR|vix_calm|regime50|PYR_TRAIL / D001|MKT|BAR3|ib30_wide|both|T60 / H2_L2|LIM_VWAP|BAR|all|regime50|EOD / D001|MKT|BAR3|ib30_wide|both|T90
- 2026-08: H2_L2|LIM_VWAP|BAR|prev_up|both|PYR_EOD / H2_L2|LIM_VWAP|BAR|all|regime50|EOD / H2_L2|LIM_VWAP|BAR|all|regime50|TP5_EOD / D001|LIM-0.1%|FIX1.5|move30>=1.5%|regime50|PYR_TRAIL / VWAP2SD_FADE|MKT|BAR|prev_down|both|T60
- 2026-09: H2_L2|LIM_VWAP|BAR|prev_up|both|PYR_EOD / H2_L2|LIM_VWAP|BAR|all|regime50|EOD / H2_L2|LIM_VWAP|BAR|all|regime50|TP5_EOD / H2_L2|LIM_VWAP|BAR|prev_up|both|PYR_TRAIL / H2_L2|LIM_VWAP|BAR|all|regime50|HALF2_BE

## 표본 안 상위 30 (전 기간 합계, 매매 ≥ 100) — 5만 개 중 1등이라 대부분 운. 참고만

| 조합 (진입|체결|손절|필터|방향|청산) | 전체 | 2024-10~25-03 | 앞 | 뒤 |
|---|---|---|---|---|
| CONNORS_RSI2|MKT|BAR|dow_ex_mon_fri|regime50|PYR_EOD | 240회 · 합계 +159.4R · 평균 +0.664R · 승률 20% · 낙폭 -46.7R · t 1.37 | +54.0R | -34.2R | +139.6R |
| CONNORS_RSI2|MKT|BAR|dow_tue_thu|regime50|PYR_EOD | 240회 · 합계 +159.4R · 평균 +0.664R · 승률 20% · 낙폭 -46.7R · t 1.37 | +54.0R | -34.2R | +139.6R |
| CONNORS_RSI2|MKT|BAR|dow_tue_thu|both|PYR_EOD | 240회 · 합계 +159.4R · 평균 +0.664R · 승률 20% · 낙폭 -46.7R · t 1.37 | +54.0R | -34.2R | +139.6R |
| CONNORS_RSI2|MKT|BAR|dow_ex_mon_fri|both|PYR_EOD | 240회 · 합계 +159.4R · 평균 +0.664R · 승률 20% · 낙폭 -46.7R · t 1.37 | +54.0R | -34.2R | +139.6R |
| FVG_RETRACE|LIM-0.1%|BAR|atr_hi|long|PYR_EOD | 187회 · 합계 +122.2R · 평균 +0.654R · 승률 25% · 낙폭 -47.2R · t 0.93 | -9.8R | +116.2R | +15.8R |
| FVG_RETRACE|LIM-0.1%|BAR|atr_hi|both|PYR_EOD | 249회 · 합계 +122.2R · 평균 +0.491R · 승률 19% · 낙폭 -46.8R · t 0.89 | +25.0R | +97.8R | -0.6R |
| EMA9_20_CROSS|MKT|BAR|vix_hi|both|PYR_EOD | 134회 · 합계 +120.9R · 평균 +0.902R · 승률 14% · 낙폭 -43.4R · t 1.43 | +102.2R | -34.5R | +53.2R |
| VWBF1|MKT|BAR|gap_in_range|regime50|PYR_EOD | 178회 · 합계 +120.7R · 평균 +0.678R · 승률 21% · 낙폭 -43.2R · t 1.60 | +52.5R | +20.4R | +47.7R |
| VWBF1|LIM-0.1%|BAR|gap_in_range|regime50|PYR_EOD | 164회 · 합계 +120.0R · 평균 +0.732R · 승률 21% · 낙폭 -40.0R · t 1.56 | +58.6R | +16.7R | +44.8R |
| CONNORS_RSI2|LIM_VWAP|BAR|dow_ex_mon_fri|regime50|PYR_EOD | 187회 · 합계 +119.5R · 평균 +0.639R · 승률 17% · 낙폭 -33.1R · t 1.07 | +50.4R | -16.1R | +85.3R |
| CONNORS_RSI2|LIM_VWAP|BAR|dow_tue_thu|both|PYR_EOD | 187회 · 합계 +119.5R · 평균 +0.639R · 승률 17% · 낙폭 -33.1R · t 1.07 | +50.4R | -16.1R | +85.3R |
| CONNORS_RSI2|LIM_VWAP|BAR|dow_ex_mon_fri|both|PYR_EOD | 187회 · 합계 +119.5R · 평균 +0.639R · 승률 17% · 낙폭 -33.1R · t 1.07 | +50.4R | -16.1R | +85.3R |
| CONNORS_RSI2|LIM_VWAP|BAR|dow_tue_thu|regime50|PYR_EOD | 187회 · 합계 +119.5R · 평균 +0.639R · 승률 17% · 낙폭 -33.1R · t 1.07 | +50.4R | -16.1R | +85.3R |
| FVG_RETRACE|LIM-0.1%|BAR|ret5_cold|both|PYR_EOD | 105회 · 합계 +117.7R · 평균 +1.121R · 승률 17% · 낙폭 -23.0R · t 0.90 | +17.6R | +115.2R | -15.1R |
| RED_TO_GREEN|MKT|BAR|all|both|PYR_EOD | 142회 · 합계 +116.0R · 평균 +0.817R · 승률 22% · 낙폭 -39.9R · t 1.36 | +13.6R | -30.7R | +133.0R |
| VWBF1|LIM_VWAP|BAR|gap_in_range|regime50|PYR_EOD | 176회 · 합계 +115.2R · 평균 +0.655R · 승률 21% · 낙폭 -52.4R · t 1.53 | +51.6R | +18.6R | +45.0R |
| CONNORS_RSI2|MKT|BAR|prev_up|both|PYR_EOD | 216회 · 합계 +114.2R · 평균 +0.529R · 승률 19% · 낙폭 -68.7R · t 1.12 | -32.3R | -16.0R | +162.5R |
| CONNORS_RSI2|MKT|BAR|prev_up|regime50|PYR_EOD | 216회 · 합계 +114.2R · 평균 +0.529R · 승률 19% · 낙폭 -68.7R · t 1.12 | -32.3R | -16.0R | +162.5R |
| FVG_RETRACE|LIM-0.1%|BAR|prev_down|long|PYR_EOD | 125회 · 합계 +113.7R · 평균 +0.910R · 승률 22% · 낙폭 -32.7R · t 0.87 | -0.4R | +124.2R | -10.1R |
| FVG_RETRACE|LIM-0.1%|BAR|gap_in_range|long|PYR_EOD | 152회 · 합계 +109.0R · 평균 +0.717R · 승률 26% · 낙폭 -28.2R · t 0.83 | -10.0R | +116.9R | +2.1R |
| RED_TO_GREEN|LIM-0.1%|BAR|not_earn_react|both|PYR_EOD | 123회 · 합계 +108.3R · 평균 +0.881R · 승률 20% · 낙폭 -38.8R · t 1.25 | +11.9R | -29.9R | +126.4R |
| RED_TO_GREEN|LIM-0.1%|BAR|all|both|PYR_EOD | 130회 · 합계 +107.4R · 평균 +0.826R · 승률 19% · 낙폭 -44.0R · t 1.24 | +18.8R | -34.3R | +123.0R |
| EMA9_20_CROSS|MKT|BAR|prev_up|both|PYR_EOD | 174회 · 합계 +104.6R · 평균 +0.601R · 승률 21% · 낙폭 -35.4R · t 1.47 | +76.6R | -18.4R | +46.5R |
| FVG_RETRACE|MKT|BAR|prev_down|long|PYR_EOD | 146회 · 합계 +104.1R · 평균 +0.713R · 승률 22% · 낙폭 -26.7R · t 0.90 | +2.8R | +99.6R | +1.7R |
| EMA9_20_CROSS|MKT|BAR|all|both|PYR_EOD | 310회 · 합계 +103.9R · 평균 +0.335R · 승률 18% · 낙폭 -58.2R · t 1.11 | +93.5R | -39.1R | +49.6R |
| RED_TO_GREEN|MKT|BAR|rvol30<1|both|PYR_EOD | 103회 · 합계 +103.9R · 평균 +1.009R · 승률 27% · 낙폭 -25.7R · t 1.33 | +24.7R | -23.5R | +102.8R |
| FVG_RETRACE|MKT|BAR|atr_hi|long|PYR_EOD | 212회 · 합계 +101.3R · 평균 +0.478R · 승률 25% · 낙폭 -40.5R · t 0.87 | -16.5R | +94.9R | +23.0R |
| RED_TO_GREEN|MKT|BAR|not_earn_react|both|PYR_EOD | 134회 · 합계 +96.1R · 평균 +0.717R · 승률 22% · 낙폭 -35.2R · t 1.17 | +7.6R | -26.7R | +115.2R |
| AVBF_PDH15|LIM_VWAP|BAR2|vix_hi|both|PYR_EOD | 136회 · 합계 +95.9R · 평균 +0.705R · 승률 27% · 낙폭 -17.6R · t 1.87 | -1.5R | +37.3R | +60.1R |
| CONNORS_RSI2|LIM-0.1%|BAR|prev_up|both|PYR_EOD | 178회 · 합계 +95.5R · 평균 +0.537R · 승률 18% · 낙폭 -66.2R · t 0.93 | -29.7R | -27.8R | +153.0R |

## 부품별 평균 기여 (그 부품을 가진 모든 조합의 매매당 평균 R, 전 기간)

- **진입**: GAP_FADE +0.384 · CAPIT_FADE +0.236 · TURTLE_SOUP +0.150 · PB2 +0.115 · D001 +0.070 · WEDGE_3PUSH +0.070 · PB2_ALLDAY +0.067 · RED_TO_GREEN +0.062 · NOISE +0.061 · MOM60 +0.046 · SQUEEZE +0.036 · PDH_RETEST +0.032 · OUTSIDE_REV +0.016 · DONCHIAN20 -0.000 · LIQ_SWEEP -0.008 · HOD -0.009 · VWBF1 -0.011 · FIRST5_DIR -0.015 · CONFL_FADE -0.020 · BULL_FLAG -0.024 · LVL_BREAK_RETEST -0.024 · VWBF25 -0.026 · MSB -0.028 · OR15_FAIL2 -0.029 · ORB30 -0.034 · CONNORS_RSI2 -0.034 · H2_L2 -0.034 · AVBF_PDH2 -0.035 · OR15_FAIL -0.038 · FIRST_BAR -0.038 · ACD -0.044 · RSI_DIV -0.047 · RSI_PB -0.047 · VWBF15 -0.048 · VWAP_RECLAIM -0.051 · FVG_RETRACE -0.053 · AVBR_WK15 -0.054 · EMA9_20_CROSS -0.059 · INSIDE_BREAK -0.060 · ABCD -0.060 · PIN_BAR -0.060 · EMA_PB -0.061 · AVBR_PDH15 -0.062 · OPEN_RECLAIM -0.062 · VWBF2 -0.065 · DRIVE_PB -0.067 · SPRING -0.067 · AVBF_PDH15 -0.073 · VWAP2SD_FADE -0.074 · KELTNER_BREAK -0.075 · VWBR15 -0.076 · BB200_FADE -0.080 · AVBF_WK15 -0.080 · GAPGO -0.085 · VWBR2 -0.086 · NR4_BREAK -0.087 · AVBF_PDL15 -0.094 · DOUBLE_BOT -0.094 · VOL_SURGE -0.112 · AVBF_WK2 -0.118 · VWAP1SD_PB -0.132 · VOLSPIKE -0.156 · BB200_WALK -0.160
- **체결**: LIM_VWAP -0.034 · MKT -0.038 · LIM-0.1% -0.048
- **손절**: ATR0.4 -0.021 · FIX2.5 -0.021 · BAR2 -0.038 · BAR3 -0.038 · FIX1.5 -0.042 · BAR -0.078
- **날 필터**: earn_react +0.105 · rvol30>=1.3 -0.002 · ret5_cold -0.006 · ib30_wide -0.018 · gap<1% -0.023 · move30>=1.5% -0.032 · rvol30<1 -0.034 · dow_tue_thu -0.035 · dow_ex_mon_fri -0.035 · gap_in_range -0.039 · prev_down -0.041 · ret5_hot -0.041 · atr_hi -0.042 · vix_calm -0.044 · all -0.045 · vix_hi -0.046 · prev_up -0.048 · atr_lo -0.049 · gap>=1% -0.050 · gap_out_range -0.051 · not_earn_react -0.053 · vix9_fear -0.054 · prev_nr7 -0.074
- **방향**: regime50 -0.027 · both -0.036 · long -0.063
- **청산**: T90 -0.019 · EOD -0.024 · T60 -0.029 · TP2_120 -0.031 · TP3_120 -0.031 · TP5_EOD -0.032 · HALF2_BE -0.036 · TRAIL_ATR -0.037 · BE3 -0.038 · TRAIL_VWAP -0.045 · T30 -0.050 · PYR_TRAIL -0.074 · PYR_EOD -0.082
