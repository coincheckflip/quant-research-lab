# -*- coding: utf-8 -*-
"""d_soxx.py — D1~D6 를 반도체(SOXX·^SOX 지수·SOXL 실제)에 같은 숫자로 (d_full.py run 재사용; SW S5 와 D3 가 같은 '눌림' 계열인지 확인). 새 규칙 아님."""
import io, contextlib, sys, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
with contextlib.redirect_stdout(io.StringIO()):
    import d_full as F
for name, k, label in (("SOXX", 1, "SOXX 1배"), ("SOXX", 3, "SOXX×3 합성(SOXL 근사)"), ("IDX_SOX", 3, "^SOX×3 합성(1994~)"), ("SOXL", 1, "SOXL 실제")):
    F.run(name, k, label)
