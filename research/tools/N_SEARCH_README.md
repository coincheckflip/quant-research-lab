# N-search 도구 사용법 (2026-10-12)
실행은 numpy 가 있는 `python3.13` (`python3` 에는 없음). 작업 디렉터리 = 저장소 루트. pkl 은 임시 폴더에 둔다(수백 MB 가능).

| 파일 | 역할 |
|---|---|
| `n_search.py` | 핵심: 청산 시뮬(`sim`, 200개 조합 벡터화) · 특징 · 방향 규칙 28개 · 필터 · 트리거 · 평가(`evaluate`, 워크포워드) · 추적/분할(`sim2`) · 가격대 터치 · σ 비례(`sim_scaled`) |
| `n_search_run.py <단계> <out.pkl>` | 단계: v1 v2 v5(추적·분할) v6=`band` v7(σ청산) v8 `cal` `vote` `ridge` `bond` `bond2` `bond3`, 무작위 기준선 `rand` `rand5` `randband` `randcal` `rand7` `rand8` `randbond…`. 환경변수 `NULL_SEED`(릿지 레이블 섞기) `RIDGE_LAM` `RIDGE_MONTHS` |
| `n_search_report.py in.pkl out.md 제목 [기준선.pkl]` | 부품별 성적표 · 워크포워드 대표 · 무작위 기준선 비교. 청산 세트가 다르면 `EXSET=2`(추적/분할) `EXSET=3`(σ) |
| `n_search_fwd.py *.pkl` | 앞·뒤로 고른 조합의 새 날짜 성적(선택 편향 점검) |
| `n_chain.py` / `n_chain_eval.py` | 반복 익절(하루 여러 번) |
| `n_forward.py` | **관찰 대상 W1~W7 새 날짜 채점** (매 세션 돌리기) |
| `n_ablate_w5.py` | W5 조건 하나씩 빼기 |
| `own_lab_m9.py` | M9 변동성 벽 |
| `n_search_selftest.py` | sim() 자체 검증(느린 루프와 3000개 비교, 0 불일치) |

규칙: 평가 기간 앞=~2025-09-30 · 뒤=~2026-09-22 · 새=그 뒤. 숫자는 결과 보기 전에 코드 머리말/단계 정의에 적고, 바꾸려면 새 이름. 무작위 기준선과 비교하기 전에는 '표 상위 줄' 을 후보라 부르지 않는다.
버그 사례: v6 첫 실행에서 이미 띠 밖인 날을 레벨 가격에 체결하는 미래정보 버그가 승률 78% 로 드러남(`n_search_v6.md` 참고).
