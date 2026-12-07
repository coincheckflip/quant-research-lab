# -*- coding: utf-8 -*-
"""
y050_g18_xsym_wick — G18 ② + 반대 꼬리(≤10%) 규칙(y045 와 같은 구조)을 다른 종목 7개에 일 고저폭 비례로 적용 (메커니즘 일반성 확인)

[결과 보기 전에 고정한 값]
  종목: SOXX·QQQ·NVDA·AMD·AVGO·MU·TSM. 규칙은 eye/xsym_test.py 머리말의 값(SOXL 퍼센트 ÷ SOXL 일 고저폭 중앙 6.40% 의 배수 × 그 종목 일 고저폭 중앙값).
  기간 full(2025-10-01~2026-09-22)·old(2024-10-04~2025-09-19). 트랙 D 판정 대상 아님(SOXL 기준 비교 기준선이 없음) — 종목별 평균 R 과 꼬리 필터 유무 차이만 본다.
  사전 기준: 꼬리 필터가 필터 없음보다 평균 R 이 높은 (종목, 기간) 쌍이 14개 중 11개 이상이면 '일반성 지지', 8개 미만이면 '지지 없음'.
실행: python research/tests/y050_g18_xsym_wick.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eye"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xsym_test as X  # noqa: E402

if __name__ == "__main__":
    X.main_syms = None
    sys.argv = [sys.argv[0], "SOXX", "QQQ", "NVDA", "AMD", "AVGO", "MU", "TSM"]
    X.main()
