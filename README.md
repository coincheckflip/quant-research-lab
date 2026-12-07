# quant-research-lab

미국 주식·ETF(바이낸스/비트겟 주식 선물로 거래 가능한 종목) 단타·스윙 신호를 **과적합 없이** 찾기 위한 개인 퀀트 연구 기록과 도구 모음입니다.

A personal quant research lab for finding intraday/swing signals on US stocks & ETFs (tradable as Binance/Bitget stock perpetuals), built around strict anti-overfitting discipline.

## 핵심 방식 / Methodology
- **사전등록(pre-registration)**: 결과를 보기 전에 가설·숫자를 고정하고 해시로 잠금 (`research/locks.jsonl`)
- **기간 봉인**: 찾기(discovery) / 확인(holdout) 기간을 나누고 확인 기간은 한 번만 연다
- **미래 정보 금지**: 완성된 봉까지만 사용, 다음 봉 시가 진입 (`research/lib_ta.py`)
- **워크포워드**: 매달 그 전 데이터만으로 규칙·모델 선택 (`research/lib_wf.py`)
- **비용 반영**: 거래소 수수료(메이커/테이커)와 종목별 호가 차이

## 구조 / Layout
| 폴더 | 내용 |
|---|---|
| `research/` | 연구 하네스(`harness.py`), 지표·시뮬레이터(`lib_ta.py`), 엔진(`engine/`), 가설 스크립트(`tests/`), ML 실험(`ml/`), 결과 보고서(`reports/`), 실험 카드(`cards/`) |
| `research/binance_universe/` | 바이낸스 주식 선물 종목 선별·전진 검증 |
| `docs/research_notes/` | 실험 작업서·결과 문서(한국어). 실패한 실험도 그대로 남김 |
| `tools_pc/` | 데이터 수집기(Databento, Bitget 읽기 전용, 토스증권 Open API), 대시보드 서버, 코드 지도 생성기 |
| `kits/trading-research-kit/` | 초보자용 퀀트 연구 키트(Claude 스킬 형식, 영어): 목표 역산·비용·엣지 검사·전략 감사(미래정보 탐지·무작위 진입 기준선·봉인 검증)·인기 지표 114개 백테스트. 예전에 Whop 에서 팔던 'Quant Starter Kit' 를 무료 공개 |
| `soxl_monitor.py` | 실시간 신호 모니터(토스증권 API) |

## 데이터
원본 시세 데이터는 데이터 제공사 약관 때문에 포함하지 않습니다. `tools_pc/` 의 수집 스크립트로 직접 받으세요.
API 키는 모두 환경변수(`.env`)에서 읽습니다. `.env` 는 절대 커밋하지 마세요.

## 주의
투자 조언이 아닙니다. 대부분의 실험은 "안 통함"으로 끝났고, 그 기록을 그대로 공개합니다.

## License
MIT
