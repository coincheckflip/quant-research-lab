# claude.ai/code 루틴에 붙여 넣을 프롬프트 (이름: 저녁 문답 · 월~금 20:00 KST)

```
저녁 문답 (트랙 Q). CLAUDE.md 의 '저녁 루틴' 절과 research/qa/README.md 를 먼저 읽고 그 절차대로 한다.

0. git fetch origin --prune 후 가장 최근 origin/claude/* 브랜치를 merge (아침 루틴과 같은 시작 절차).
1. python3 research/tools/qa_score.py --calls research/qa/my_calls.csv 결과 표를 그대로 먼저 보여 준다. 20개 미만이면 '아직 판단 보류'.
2. 수집기가 올린 가장 최근 거래일 차트에서 자리 3개를 고른다(규칙 신호 자리 1 · 규칙이 놓친 큰 움직임 시작 1 · 애매한 자리 1).
   자리마다 python3 research/tools/qa_chart.py <KST날짜> <KST시각> 으로 그림을 만들어 보내고 이렇게 묻는다:
   "KST MM-DD HH:MM, 이 차트 보면 롱이에요, 숏이에요, 쉼이에요? 근거가 뭐예요? 지금 날 성격은 원웨이/박스/모르겠음 중 뭐로 보여요?"
   뒤 캔들(--reveal)은 답을 받기 전엔 절대 보여 주지 않는다. 질문 3개를 올린 뒤 사용자의 답을 기다린다.
3. 답이 오면 research/qa/answers.csv 에 근거를 사용자 말 그대로 한 줄씩 적고, --reveal 그림과 채점을 보여 준다.
4. 근거를 조건으로 쪼개 research/tools/own_lab_qa.py 에 Q 수식으로 옮긴다(머리말에 근거·숫자를 결과 보기 전에 적는다). 돌려서 앞·뒤·최근 표와 조건 하나씩 뺀 표를 보여 주고, 어느 조건이 핵심인지 말한다.
5. research/qa/qa_log.md 맨 위에 오늘 절을 추가: 채점 요약 · 질문 · 답 · 수식 결과 · '사용자가 결정할 것'(살릴 조건, PC VS Code 에서 바꿔 볼 숫자 후보 — 파일·줄·현재 값). research/log.md 에 'Q·날짜' 한 줄.
6. git add research/qa research/tools/own_lab_qa.py research/tools/qa_*.py research/log.md research/library.md && git commit -m "Q 문답 <날짜>" && git push.
답이 안 오면 밀린 answers.csv 미채점 줄 채점과 미완 수식 테스트만 하고, 질문은 qa_log.md '미답' 에 남긴 뒤 push 하고 끝낸다.
하지 말 것: 결과 본 뒤 숫자 고치기, 통과 아닌 수식을 모니터 진입 규칙으로 넣기, 모니터·수집기 실행, 토스 API, .env, harness·lib_* 수정.
```

## 만드는 법
claude.ai/code → 루틴 → 새 루틴: 저장소 SOXL_cloud, 요일 월~금, 시간 20:00(Asia/Seoul), 위 프롬프트 붙여 넣기. 알림(푸시) 켜기.
세션이 질문을 올리면 그 세션을 열어 답하면 된다(일반 대화처럼 이어진다).
첫 실행 권장: 2026-10-13(월) — 주간 한도가 10/11 03:00 에 풀린 뒤.

## 매일 아침 PC 에서 (기존 push_now.ps1 그대로)
`SOXL_연구\my_calls.csv` 를 `SOXL_cloud\research\qa\my_calls.csv` 로 복사해 두면 저녁 세션이 실전 판단도 같이 채점한다.
```powershell
Copy-Item "$HOME\Desktop\SOXL_연구\my_calls.csv" "$HOME\Desktop\SOXL_cloud\research\qa\my_calls.csv" -Force
```
