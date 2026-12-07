# 탐색 엔진 (트랙 I)

부품 6종을 바꿔 끼우며 모든 조합의 '날짜별 R' 을 한 번에 계산하고(약 15초), **워크포워드**로만 평가한다.

| 부품 | v1 개수 | 위치 |
|---|---|---|
| 진입 신호 | 20 (v2) | `parts.ENTRIES` — 함수(D) → {방향: (5분봉 인덱스, 기준가)} |
| 체결 | 3 | `parts.EXECS` (시장가 · 지정가 −0.1% 15분 · VWAP 지정가 30분, 닿아야 체결) |
| 손절 | 6 | `parts.STOPS` (BAR2 = ② 그대로: 신호 봉 저점, 1.5~2.5%) |
| 날 필터 | 10 | `parts.FILTERS` — 함수(D) → bool, 전날까지 정보 + 그 시각까지 정보 |
| 방향 | 3 | both · long · regime50(50일선 위면 롱만, 아래면 숏만) |
| 청산 | 11 | `parts.EXITS` + `parts.sim` (불타기 PYR_EOD·PYR_TRAIL 포함) |

- 하루 1회(그날 가장 먼저 나온 신호), 비용 0.08%, 15:55 청산, 같은 분 손절 우선.
- 검증: 엔진의 `PB2|MKT|BAR2|all|both|TP3_120` 은 harness ② 와 151일 중 151일 같은 매매(설정 세션 확인).
- 데이터 시작 2024-12-13(50일 예열), 판정 데이터 끝 2026-09-22, 그 뒤는 `forward` 전용.

## 명령
```
python3 research/engine/run.py build     # 행렬 → research/_cache/engine_vN.npz
python3 research/engine/run.py report    # reports/engine_vN.md
python3 research/engine/run.py forward   # 새 날짜 전진 시험 → reports/engine_vN_forward.md
```

## 규칙
- 부품을 더하면 `run.VERSION` 을 올린다. 옛 보고서는 남긴다.
- 대표 선택 규칙(6개월 · lcb · 5개)만 판정에 쓴다. 18가지 선택 규칙 표는 고지용.
- '표본 안 상위 30' 은 수만 개 중 1등이라 착시 — 그것만으로 후보를 만들지 않는다.
- 엔진이 고른 조합을 tests/ 의 가설로 옮겨 harness 판정을 받는 것은 허용(새 가설 이름, 계열 최대 3).

## 무작위 탐색 (search.py, 사용자 PC 매일 14:00~22:30)
그리드에 없는 차원까지: 숫자 무작위 + 신호 봉 길이(1·3·5·15분) + 시간대 + 크기 조절 4종 + 필터 0~2개(문턱 무작위). 같은 워크포워드로 채점, 결과 research/search/search_report.md.
