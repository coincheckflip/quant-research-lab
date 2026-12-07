# Audit report — cheat_v1 (search period)

**INVALID (look-ahead).** Net +0.240% per trade after 0.15% cost · 780 trades · gross +0.390% (beats random entries [+0.018%] in 100% of runs).

## Decide
- **Do not trust these results.** The signal uses data from after the bar (see 'Suspected look-ahead bars'). Every number below is invalid. Fix the strategy code and re-run under a new name.

## Changed
- Card `card_cheat.json` (hash 4b70d873ebe2) · strategy `strat_cheat.py` (hash 99d19218f436). Logged to `trials.jsonl`.
- Trial count: #1 in this family · #2 overall (the more you test, the more likely a lucky result).

## Found

| Check | Value | Result |
|---|---|---|
| Look-ahead check | 214 mismatches out of 360 bars recomputed on truncated data | ✘ |
| Trades | 780 (need ≥100) | ✔ |
| Net mean per trade | +0.240% (need ≥+0.10%) | ✔ |
| Date-clustered bootstrap 95% | +0.194 ~ +0.287% | ✔ |
| Percentile vs. random entries | 100.0% (random mean +0.018%, need ≥95) | ✔ |
| Cost x2 | +0.090% | ✔ |
| First / second half, net | +0.260% / +0.220% | ✔ |
| Profit concentration | CCC 42% (need ≤30%) | ✘ |

### Summary
| Item | Value |
|---|---|
| Trades / trading days | 780 / 260 |
| Win rate (net > 0) | 61.8% |
| Gross / net per trade | +0.390% / +0.240% |
| Gross edge ÷ cost | +2.60 |
| Avg win / avg loss | +0.734% / -0.558% (ratio +1.31) |
| Longest losing streak | 10 |
| Max drawdown (simple sum of trade %) | 5.16%p |
| Exit reasons | target 378, stop 232, time 170 |

### By year
| Year | Trades | Net mean | Win rate |
|---|---|---|---|
| 2021 | 780 | +0.240% | 62% |

### Long / short
| Side | Trades | Net mean |
|---|---|---|
| Short | 373 | +0.281% |
| Long | 407 | +0.203% |

### Top 10 symbols (net sum)
| Symbol | Trades | Mean | Sum |
|---|---|---|---|
| CCC | 260 | +0.304% | +78.92%p |
| AAA | 260 | +0.230% | +59.87%p |
| BBB | 260 | +0.187% | +48.58%p |

### Suspected look-ahead bars (first 10)
| Symbol | Bar | Signal (full data) | Signal (truncated) |
|---|---|---|---|
| AAA | 2021-01-05 10:07:00 | -1.0 | 0.0 |
| AAA | 2021-01-05 12:50:00 | -1.0 | 0.0 |
| AAA | 2021-01-06 11:13:00 | 1.0 | 0.0 |
| AAA | 2021-01-08 10:56:00 | 1.0 | 0.0 |
| AAA | 2021-01-11 13:50:00 | -1.0 | 0.0 |
| AAA | 2021-01-13 12:10:00 | -1.0 | 0.0 |
| AAA | 2021-01-14 13:59:00 | 1.0 | 0.0 |
| AAA | 2021-01-18 12:36:00 | -1.0 | 0.0 |
| AAA | 2021-01-29 13:48:00 | 1.0 | 0.0 |
| AAA | 2021-02-02 10:28:00 | 1.0 | 0.0 |

### Engine assumptions
- Signals are confirmed at bar close -> entry at next bar open. If stop and target are both hit in one bar, the stop wins. If the open gaps past a level, fill at the open.
- Random baseline: for each trade, same symbol, same day, same side, random entry time (same exits). This filters out directional drift (e.g. longs in a bull market).
- Bootstrap is clustered by date (several signals on one day = one bet). Real-world slippage must be included in the cost %.
- This is a historical backtest audit, not investment advice.