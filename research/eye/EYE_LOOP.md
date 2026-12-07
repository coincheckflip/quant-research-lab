# 트랙 EYE — 운영자 눈 → 수치 (2026-10-15 ~ 10-18, 클라우드 세션 지침)

> 운영자 지시(2026-10-15): "이번 주 일요일까지 SOXL **진입·손절 타점**만 계속 돌린다. ② 를 이길 때까지 멈추지 않는다.
> 내 타점의 공통점을 뽑아 수치로 만들되, 수치로만 하면 눈으로 볼 때만큼 안 나오니 **잘게 쪼개서** 돌린다.
> 탈락이라고만 남기지 말고 **왜 탈락인지 자세히** 남겨서, 내가 '그 수치보단 이 정도가 맞았겠다'를 적으면 그걸로 다시 백테스트한다.
> 내 타점만 하지 말고 아룬·칼만을 찾았을 때 같은 일반 탐색도 **내 눈 2 : 일반 1** 로 섞는다."

## 세션 진행
1. CLAUDE.md '세션 시작' 1~2 (fetch·merge, date, 데이터 마지막 날짜).
2. `research/state.json` 의 `current.todo` 에 **이번 세션 묶음 6개 이상**(y 묶음 번호)을 먼저 적는다. 한 묶음 = 가설 3개(내 눈 F 2 + 일반 G 1).
3. 묶음 하나 끝날 때마다: `research/log.md` 줄 추가 → 보고서 → `git add -A research && git commit -m "EYE 묶음 yNNN" && git push`. 그리고 **바로 다음 묶음**. 사용량이 끝나거나 목록이 빌 때까지 멈추지 않는다(최소 45분 규칙도 지킨다).
4. 마지막 메시지: **사용자가 결정할 것 / 바꾼 것 / 찾은 것** + "카드 확인 요청" 목록.

## 묶음 하나
0. **운영자 피드백 먼저**: `research/eye/feedback.md` 에 `→ yNNN` 표시 없는 줄이 있으면 그걸 F 자리 맨 앞 가설로 만든다(META.parent = 그 카드, META.source = 운영자 말 그대로). 만든 뒤 줄 끝에 `→ yNNN (묶음 N)`.
   `research/eye/my_calls.csv` 가 `calls_features.md` 보다 새것이면 `python research/eye/calls_snapshot.py` 먼저.
1. 가설 고르기: `research/eye/queue_eye.md` 의 순서(내 눈 F 2 + 일반 G 1). 견제 3줄(왜 통할까 / 왜 안 통할까 / 착시 위험)을 보고서 초안에.
2. 코드: `research/tests/_template_eye.py` 를 `research/tests/yNNN_이름.py` 로 복사, '고정 값' 블록·META 만 바꾼다. 조건은 `eye_lib.feats()` 이름(뜻은 `EYE_FEATURES.md`). 새 부품이 필요하면 가설 파일 안에 함수로 만든다(eye_lib 를 고치면 이전 가설 재현이 깨지므로 **eye_lib.py 는 고치지 않는다** — 고칠 일이면 `eye_lib2.py` 로).
   - 문턱은 `calls_features.md` 의 운영자 값 또는 feedback 값에서 출발하고 META.conds '이유' 칸에 출처를 적는다. 한 부품의 값을 여러 개 보려면 값마다 별도 가설(최대 4개, 잠그기 전에 전부 정함).
3. `python research/tests/yNNN_x.py --period smoke` 로 오류만 확인 → `python research/harness.py lock research/tests/yNNN_x.py "설명"` → `python research/tests/yNNN_x.py`
   - 판정은 **트랙 D(돈 기준, full 2025-10-01~2026-09-22)**: 매매 ≥ ②×1.3 · 합계 R ≥ ② · 승률 ≥ 50% · 평균 R > 0 · 비용 0.30% 에도 > 0 · 최대 낙폭 ≥ −8R. (트랙 A 는 닫혀 있다.) 통과하면 `scoreboard_list.txt` 후보로 보고 — 모니터는 바꾸지 않는다.
   - 실행하면 `research/cards/yNNN_x.md` 카드가 자동으로 생긴다.
4. **카드 마무리(손으로)**: ① '미래 정보 점검:' 줄 채우기 ② 맨 아래 `## 7. 클로드 해석` — 주원인(조건 이름·숫자), 운영자께 물을 것 1~3개(KST 시각을 넣어 차트로 확인할 수 있게), 문턱 제안은 **'제안'으로만**(스스로 바꿔 다시 돌리지 않는다).
5. `research/log.md`: `| y004 | EYE·F2 쌍바닥+원웨이 거름 | 규칙 한 줄 | full 61회 승률 48% +0.12R 합계 +7.3R · 주원인: … · [카드](cards/y004_x.md) | 불통과 |`
6. 보고서 `research/reports/batch_yNNN.md`: 맨 위 '사용자가 결정할 것'(카드 확인 요청 포함) → CLAUDE.md 의 '5,000만 원 도달 확률' 한 줄(후보가 없으면 "새 후보 없음 — 이전 값 유지") → 결과 표 → 가설별.
7. `queue_eye.md` 에서 끝낸 줄 [x] + 결과 한 줄, 다음 묶음 순서 갱신.

## 지키는 것
- 탈락 가설은 지우지 않는다(보관·나중 비교용).
- 손절도 시험 대상: 같은 진입에 손절만 다른 가설(F8). 운영자 손절 = 당일 저점(`day`) · 판단 무효선=직전 고점(`swing`) · 쌍바닥 아래(`dbl`) · 신호 봉(`bar`).
- 미래 정보 금지·결과 본 뒤 숫자 바꾸기 금지는 CLAUDE.md 그대로. 결과가 너무 좋으면(승률 75%+) 미래 정보부터 의심.
- SOXX 기준 지시(CLAUDE.md)는 이 트랙에선 **참고**로: 운영자 타점이 SOXL 차트에서 나온 것이라 기본은 SOXL. 통과 후보가 나오면 SOXX 로도 한 번 돌려 둘 다 적는다.

## 파일
| 파일 | 내용 |
|---|---|
| `EYE_FEATURES.md` | 운영자 패턴 P1~P8 분해표, 부품 사전, 문턱 고르는 법 |
| `eye_lib.py` | feats / exit_feats / stop_price / track_eye / Funnel (고치지 않음) |
| `card.py` | 상세 카드 작성 |
| `calls_snapshot.py` → `calls_features.md` | 운영자 타점마다 부품 값 |
| `my_calls.csv` | 운영자 판단 기록 사본 (PC `my_calls.csv` 2026-10-15 02:44) |
| `feedback.md` | 운영자가 '내 눈엔 이 값' 을 적는 곳 |
| `queue_eye.md` | 대기열 (F 내 눈 / G 일반) |
| `pc_batch_001/` | PC 에서 먼저 돌린 묶음 1 (h001 쌍바닥 돌파 O 4회 0%, h002 돌파 X 55회 42% +0.13R, h003 효율비 234회 41% +0.06R — 모두 PC harness 트랙 A 기준 불통과) |
