# ML001 실행 출처

- 실행일: 2026-10-17 (Asia/Seoul)
- 기준 Git HEAD: `8bc375778efc18e3b89530cb09941a122751b9d9`
- Python: 3.12.14 (64-bit Windows)
- NumPy: 2.3.5
- pandas: 3.0.1
- 입력: `toss_data/soxl_lab/SOXX_1m.csv` (39,495,422 bytes), SHA-256 `9A89F2E70DBDF4FFBE498C8926A31DEF91F939263A17DB4F49AB4E7655E8CD31`
- 입력: `toss_data/soxl_lab/SOXL_1m.csv` (61,697,845 bytes), SHA-256 `77105516044958C516744ECFFBF7698A6D744B533B9DD497AC8C3400EC99AB62`
- 최종 후보 신호 구간은 10:00–14:30 ET(`m<=300`)로 고정했다. 구현 상한을 점검한 뒤 이 범위로 모든 모델·대조·순방향 출력을 재생성했다.
- 방향·30분 시간대 층화 무작위 대조는 고정 홀드아웃에서 20,000회 실행했다.
- 실험 코드·출력은 `research/ml/runs/ML001_entrysearch/` 아래에 저장했다. 기존 저장소 추적 파일은 수정하지 않았다.
