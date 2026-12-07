# 퀀트 시스템 원문 7편 — 퀀트 펀드는 어떻게 만드나 (2026-10-19)

앞 문서(lecture_quant_papers_20261019)는 '매매 신호' 위주. 이 문서는 '시스템 만드는 법'(종목 수·결합·비용·검증).

## A. 종목 선정·분산 — 왜 다종목인가
**1. Grinold (1989, JPM) 운용의 기본 법칙** — IR = TC × IC × √BR
- IC: 예측과 실제의 상관(실력), BR: 1년간 '독립적인' 베팅 수, TC: 생각을 실제 비중으로 옮긴 정도(제약이 있으면 1 미만).
- 적용: 매매당 우위가 작아도 독립 베팅이 많으면 전체 성과가 커진다 → 다종목의 이론적 근거.
- 함정(Michaud·New Frontier 비판): 베팅이 독립이 아니면 BR이 부풀려짐. 31종목 중 반도체·기술주(NVDA·LRCX·AMAT·SMH…)는 서로 강하게 엮여 있어 실제 BR은 종목 수보다 훨씬 작음.
- 할 일: 31종목 1분봉 수익률 상관행렬 → 실효 종목 수 계산. 같은 방향·같은 묶음 동시 포지션 상한.

**2. Asness·Frazzini·Israel·Moskowitz (2014, JPM, AQR) — Fact, Fiction and Momentum Investing**
- 모멘텀은 롱·숏 양쪽이 비슷하게 기여(5.5% vs 5.1%), 대형주에서도 유효.
- 최악 낙폭: 모멘텀 단독 −77%, 가치 단독 −43%, 60/40 결합 −30%. → 서로 반대로 움직이는 전략 둘을 섞는 것이 완벽한 하나보다 낫다.
- 모멘텀 붕괴(1932, 2009 봄)는 긴 하락 뒤 급반등 때 '고베타 패자 숏'에서 발생. → 급반등 국면 숏 금지 규칙의 근거.

## B. 비용·실행
**3. Frazzini·Israel·Moskowitz (2018, AQR) — Trading Costs**
- AQR 실제 체결 약 1.7조 달러, 19년, 21개국: 실제 비용은 학술 추정보다 한 자릿수 작음. 실제 체결로 맞춘 비용 모형이 표본 밖에서도 가장 잘 맞음.
- 적용: 가정 비용(0.15%)이 아니라 **내 실제 체결 기록으로 비용을 재서** 백테스트에 넣기(종목별·시간대별).
**4. Almgren·Chriss (2000, Journal of Risk) — 최적 주문 실행**
- 비용 = 일시적 충격(스프레드 절반 + 빨리 살수록 커짐) + 영구 충격. 빨리 사면 충격 비용, 천천히 사면 가격 위험 → 둘의 효율적 경계.
- 적용: 소액이라 충격은 작음. 의미 있는 건 '스프레드 절반'이 고정비라는 점 → 스프레드 넓은 종목·시간(개장 직후)은 우위가 그만큼 커야 함.

## C. 검증 — 가장 바로 쓸 부분
**5. Harvey·Liu (2015, JPM; Man Group 공개) — Backtesting**
- 샤프 → t값 → 시험 횟수로 p값 보정(Bonferroni·Holm·BHY) → 깎인 샤프.
- 예: 20년 월간 샤프 0.75, 시험 200번 → 0.32(약 60% 감산). 샤프 0.4 미만은 50% 이상 깎이고, 1.0 넘으면 최대 25% 정도.
**6. Bailey·López de Prado (2014, JPM) — Deflated Sharpe Ratio**
- 여러 번 시험한 것(선택 편향)과 수익 분포의 비정규성을 보정한 샤프.
**7. López de Prado (2018, JPM) — The 10 Reasons Most Machine Learning Funds Fail** (읽은 SSRN 판은 함정 7개)
- 혼자 전략 하나씩 만드는 방식 실패 → 단계별로 나눈 '연구 공장'.
- 고정 시간 라벨 대신 **삼중 장벽**(변동성 기준 익절·손절 + 시간 만기) — 우리 B1 구조와 같음. 그 위에 **메타 라벨링**: 1차 규칙이 방향, 2차 모형이 '할지 말지·크기'만 결정.
- 겹치는 표본 → 교차검증 누수 → purge·embargo.
- 예: 샤프 2.5여도 100번 시험·1,250개 관측이면 DSR 약 0.90 → 95%에서 유의하지 않음.

## 우리 연구에 붙일 순서(제안)
1. 자동 연구 루프 판정에 '시험 횟수 기록 + 깎인 샤프(또는 DSR)' 추가 — 비용 거의 없음, 효과 가장 큼.
2. 2단계 가설을 메타 라벨링으로: ②는 방향만, 필터(QQQ 방향·상대 거래량·시간대)가 진입 여부 결정.
3. 31종목 상관 → 실효 종목 수, 묶음별 동시 포지션 상한.
4. 실계좌 체결로 실제 비용 측정 → 백테스트 비용 교체.

## 출처
- https://analystprep.com/study-notes/cfa-level-2/state-and-interpret-the-fundamental-law-of-active-portfolio-management-including-its-component-terms-transfer-coefficient-information-coefficient-breadth-and-active-risk-aggressiveness/
- https://newfrontieradvisors.com/media/lmmfqcvp/equity-optimization-4-fundamental-law.pdf
- https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/JPM-Fact-Fiction-and-Momentum-Investing.pdf
- https://papers.ssrn.com/abstract=3229719
- https://quantitativebrokers.com/s/Optimal-Execution-of-Portfolio-Transaction-_-AlmgrenChriss-1999.pdf
- https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF / https://www.man.com/insights/backtesting
- https://papers.ssrn.com/abstract=2460551
- https://smallake.kr/wp-content/uploads/2017/10/SSRN-id3031282.pdf
