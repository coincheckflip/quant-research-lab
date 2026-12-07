# 퀀트 원문 8편 — 다종목 단타에 쓸 지점 (2026-10-19)

목적: 1단계 기준선(B0·B1 음수, 무작위보다 나쁨, 숏이 더 나쁨) 다음에 세울 2단계 가설의 근거 찾기.

## 1. 종목 선정
**Zarattini·Barbon·Aziz (2024, SSRN, Concretum Group) — "A Profitable Day Trading Strategy for the U.S. Equity Market"**
- 미국 주식 7,000개 이상 중 그날 거래가 비정상적으로 많은 'Stocks in Play'(뉴스·실적 등) 상위 20개에만 5분 시가범위 돌파(ORB)를 적용. 2016~2023, 순수익 1,600% 이상, 샤프 2.81, 필터가 성과를 '크게' 높였다고 함.
- 주의: 동료 심사 전 논문이고 저자들이 매매 교육을 팔아서 이해관계가 있음. 비용 가정이 불분명.
- 우리 쪽 적용: 31종목을 매일 다 매매하지 말고 **그날 상대 거래량(최근 N일 같은 시각 대비) 상위 몇 개만** 매매. B0가 무작위보다 나빴던 원인이 '아무 일 없는 종목에서 신호가 난 것'일 수 있음.
- 같은 저자들의 앞선 논문(SSRN 4416622): QQQ ORB가 2016~2023 연 알파 33%(수수료 후), TQQQ 사용 시 1,484%.

## 2. 시간대·시장 방향
**Gao·Han·Li·Zhou (2018, JFE) — Market intraday momentum**: SPY의 첫 30분(전날 종가 대비) 수익률이 마지막 30분 수익률을 예측.
**Baltussen·Da·Lammers·Martens (2021, JFE) — Hedging demand and market intraday momentum**
- 선물 62개, 1974~2020. '종가 30분 전까지의 하루 수익률'이 마지막 30분을 예측. 주식 샤프 1.73(비용 미반영).
- 원인: 옵션 딜러가 감마 숏일 때 시장 방향으로 헤지 매매, **레버리지 ETF(SOXL 같은)의 장 마감 리밸런싱**. 레버리지 ETF 비중이 클수록 효과가 큼. 정보 거래가 아니라 일시적 가격 압력이라 다음 3일간 되돌림.
- 적용: (a) 마지막 30분은 그날 방향(QQQ·SOX) 쪽으로만 매매, (b) 반대 방향 숏은 막기 — 1단계에서 숏이 나빴던 것과 맞닿음, (c) 이 효과로 잡은 포지션은 오버나이트 금지. 2026-10-15 lecture_gamma_edge와 연결.
**Heston·Korajczyk·Sadka (2010, JF) — Intraday patterns in the cross-section**
- 어떤 종목이 특정 30분에 오르면 다음 날들 같은 30분에도 오르는 경향(약 40거래일 지속). 첫·마지막 30분에서 가장 강함.
- 크기: 승자-패자 차이 약 3bp, 호가 스프레드를 내면 손실. → 단독 전략이 아니라 **시간대 필터**로만 쓸 것.

## 3. 포지션 크기·헤지
**Harvey·Hoyle·Korgaonkar·Rattray·Sargaison·Van Hemert (2018, JPM, Man Group/AHL) — The impact of volatility targeting**
- 변동성에 반비례해 크기를 조절하면 주식 샤프 0.40 → 약 0.48~0.51, 극단 손실(왼쪽 꼬리)이 일관되게 줄어듦. 주식·크레딧에서만 효과가 있고 채권·원자재는 거의 없음.
- 적용: B1(변동성 환산) > B0인 결과와 같은 방향. 다종목에서는 **종목별 ATR로 1회 위험을 같게** 맞추는 것이 기본값.
**Moskowitz·Ooi·Pedersen (2012, JFE, AQR) — Time series momentum**
- 58개 선물, 지난 12개월 수익률이 앞으로의 수익률을 예측, 약 1년 지속 후 일부 되돌림.
- 적용: 단타 기간과 다르므로 직접 쓰지 않고, **일봉 추세 국면 필터**(추세 위면 롱만, 아래면 숏 허용) 근거로 사용.
- 헤지: 롱 다종목 + QQQ(또는 SOXL 숏) 일부로 시장 위험을 덜어내는 형태는 2단계 이후 과제. 원문 직접 근거는 약함.

## 4. 검증·현실 점검
**Harvey·Liu·Zhu (2016, RFS) — "…and the Cross-Section of Expected Returns"**: 수백 개 요인이 검증된 상황에서 새 발견은 **t > 3.0** 이 되어야 함. "금융 연구 결과 대부분은 아마 거짓".
- 적용: 자동 연구 루프에서 가설을 몇 개 시험했는지 세고, 합격선을 t>3(또는 부트스트랩 하한 > 0 + val 기간 재현)으로.
**Barber·Lee·Liu·Odean (2014, JFM) — The cross-section of speculator skill**
- 대만 전체 데이트레이더 1992~2006: 한 해 순이익을 내는 건 13~15%. 꾸준히 이기는 건 상위 1,000명(전체의 1% 미만). 상위 500명은 수수료 전 하루 49.5bp, 수수료 후 28.1bp.
- 적용: 실력은 '있고 지속'되지만 드묾. 우리 기준(매매당 +0.3%, 0.30% 비용 견딤)은 상위 1% 수준이라는 뜻.

## 2단계 가설 우선순위(제안)
1. H1 종목 선정: 상대 거래량 상위 N종목만 매매 (Zarattini)
2. H2 시장 방향 일치: QQQ 당일 방향과 같은 쪽만, 숏 제한 (Gao, Baltussen)
3. H3 ATR 기준 크기·손절 (Man AHL) — B1을 기본값으로
- 합격선: dev에서 t>3 근처 + val 16종목에서 부호 유지 (Harvey·Liu·Zhu)

## 출처
- https://concretumgroup.com/a-profitable-day-trading-strategy-for-the-u-s-equity-market/
- https://papers.ssrn.com/abstract=4416622
- https://academicweb.nd.edu/~zda/intramom.pdf (Baltussen et al.)
- https://profiles.wustl.edu/en/publications/market-intraday-momentum/ (Gao et al.)
- https://ar5iv.arxiv.org/html/1005.3535 (Heston et al.)
- https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf
- https://www.aqr.com/library/journal-articles/time-series-momentum
- https://nber.org/papers/w20592
- https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf
