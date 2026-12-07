# ML020 — SOXX 지지 재시험 회복 확인 로지스틱

## 판정

**로지스틱 필터 후보 없음.** 훈련 46건에서 계산한 손익분기 확률 문턱 `0.12486`을 넘긴 후보가 개발·검증·홀드아웃에서 한 건도 없었다. 따라서 분류기는 전 거래를 건너뛰었다. 학습 표본이 작고 클래스 불균형이 커 유용한 선택 점수를 학습하지 못했다.

## 고정 규칙의 진입·체결

사용자 콜의 지지 재시험·회복 관점을 SOXX 60분 지지로 구현했다. 과거 12개 완성 5분봉에서 0.4% 내 저점 세 번, 접촉 간 0.5% 반등, 마지막 접촉 6봉 이내, 양봉 종가가 지지보다 1.0% 높음을 요구했다. 같은 날 후보 간격은 150분이다. 신호는 SOXX에서만 계산하고 SOXL 다음 1분 시가에 진입했다.

거래 결과는 SOXL −2.5% 손절/+5% 목표, 150분 제한, 15:55 ET 정리, 충돌 시 손절 우선, 왕복 비용 0.08%로 계산했다. 라벨은 +5% 목표가 먼저 닿는지 여부다. 시간순 분할은 학습 2024-10-03~2025-09-30, 개발 2025-10-01~2026-02-27, 검증 2026-03-02~2026-06-30, 홀드 2026-07-01~2026-09-22다.

## 고정 규칙과 분류기의 차이

| 기간 | 고정 지지 규칙 추가 체결 | 추가 평균 R | 추가 합계 R | 로지스틱 필터 체결 |
|---|---:|---:|---:|---:|
| 개발 | 32 | +0.050 | +1.59 | 0 |
| 검증 | 52 | +0.172 | +8.96 | 0 |
| 홀드아웃 | 27 | +0.187 | +5.05 | 0 |

고정 규칙의 성과는 모델의 예측력이 아니다. 이 원래 규칙에 대한 매칭 무작위 통제는 별도 [ML021](../ML021_support_rule_control/report.md)에서 수행했다. 노출 날짜의 고정 규칙은 4건 +1.48R이지만 독립 검증이 아니다.

## 결론

ML020의 모델은 진입 후보가 아니다. 숫자를 이 run 안에서 바꾸지 않는다. 규칙 자체는 ML021의 별도 matched-random 통제와 함께만 해석한다. 역사 날짜는 이미 다른 연구에서 사용됐으므로 실전 적용 전에는 미사용 미래 날짜 검증이 필요하다.

## 산출물

- [config.md](config.md): 사전 고정 가설·특성·라벨·게이트
- [support_reclaim_logistic.py](support_reclaim_logistic.py): SOXX 사건 생성 및 분류 재생
- [metrics.csv](metrics.csv), [event_predictions.csv](event_predictions.csv), [trade_detail.csv](trade_detail.csv)
- [matched_random_controls.csv](matched_random_controls.csv), [hold_block_bootstrap.csv](hold_block_bootstrap.csv)
- [training_rows.csv](training_rows.csv), [model_parameters.csv](model_parameters.csv), [run.log](run.log)
