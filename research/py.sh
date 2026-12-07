#!/bin/sh
# 클라우드(리눅스) 실행 래퍼: harness.py 는 파이썬 3.12+ 문법이 필요하고, 3.13 에는 requests 가 없어 스텁으로 import 만 통과시킨다.
# 사용: sh research/py.sh research/tests/hNNN_x.py --period full
cd "$(dirname "$0")/.." && PYTHONPATH=research/_stub exec python3.13 "$@"
