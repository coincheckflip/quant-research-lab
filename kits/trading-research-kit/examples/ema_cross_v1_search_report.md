# Audit report — ema_cross_v1 (search period)

**FAIL.** Net -0.161% per trade after 0.15% cost · 780 trades · gross -0.011% (beats random entries [-0.015%] in 58% of runs).

## Decide
- Recommend dropping this card. To retry with different numbers, use a new name (max 3 per family) and write the numbers in the card before running.

## Changed
- Card `card_ema_cross.json` (hash 2939d46ea103) · strategy `strat_ema_cross.py` (hash 3512282dedd8). Logged to `trials.jsonl`.
- Trial count: #1 in this family · #1 overall (the more you test, the more likely a lucky result).

## Found

| Check | Value | Result |
|---|---|---|
| Look-ahead check | 0 mismatches out of 360 bars recomputed on truncated data | ✔ |
| Trades | 780 (need ≥100) | ✔ |
| Net mean per trade | -0.161% (need ≥+0.10%) | ✘ |
| Date-clustered bootstrap 95% | -0.204 ~ -0.116% | ✘ |
| Percentile vs. random entries | 58.0% (random mean -0.015%, need ≥95) | ✘ |
| Cost x2 | -0.311% | ✘ |
| First / second half, net | -0.156% / -0.166% | ✘ |
| Profit concentration | AAA nan% (need ≤30%) | ✘ |

### Summary
| Item | Value |
|---|---|
| Trades / trading days | 780 / 260 |
| Win rate (net > 0) | 34.0% |
| Gross / net per trade | -0.011% / -0.161% |
| Gross edge ÷ cost | -0.07 |
| Avg win / avg loss | +0.706% / -0.607% (ratio +1.16) |
| Longest losing streak | 12 |
| Max drawdown (simple sum of trade %) | 126.37%p |
| Exit reasons | stop 462, target 190, time 128 |

### By year
| Year | Trades | Net mean | Win rate |
|---|---|---|---|
| 2021 | 780 | -0.161% | 34% |

### Long / short
| Side | Trades | Net mean |
|---|---|---|
| Short | 370 | -0.152% |
| Long | 410 | -0.169% |

### Top 10 symbols (net sum)
| Symbol | Trades | Mean | Sum |
|---|---|---|---|
| AAA | 260 | -0.117% | -30.52%p |
| CCC | 260 | -0.155% | -40.34%p |
| BBB | 260 | -0.210% | -54.66%p |

### Engine assumptions
- Signals are confirmed at bar close -> entry at next bar open. If stop and target are both hit in one bar, the stop wins. If the open gaps past a level, fill at the open.
- Random baseline: for each trade, same symbol, same day, same side, random entry time (same exits). This filters out directional drift (e.g. longs in a bull market).
- Bootstrap is clustered by date (several signals on one day = one bet). Real-world slippage must be included in the cost %.
- This is a historical backtest audit, not investment advice.