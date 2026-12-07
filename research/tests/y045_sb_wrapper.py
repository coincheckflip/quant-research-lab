# -*- coding: utf-8 -*-
"""scoreboard.py 용 얇은 래퍼 — y045 의 run(by_day, days, days_all) 을 run(by_day, days) 모양으로 (규칙은 y045 그대로)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eye"))
import harness as H  # noqa: E402
import y045_f16b_touch08_cleanwick as Y  # noqa: E402


def run(by_day, days):
    return Y.run(by_day, days, H.all_days("SOXL")[1])[0]
