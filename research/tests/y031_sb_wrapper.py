# -*- coding: utf-8 -*-
"""scoreboard.py 용 얇은 래퍼 — y031 의 run(by_day, days, days_all) 을 scoreboard 가 부르는 run(by_day, days) 모양으로 맞춘다 (규칙은 y031 그대로)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eye"))
import harness as H  # noqa: E402
import y031_g10b_pb_vwap_or_ema21_topexit as Y  # noqa: E402


def run(by_day, days):
    return Y.run(by_day, days, H.all_days("SOXL")[1])[0]
