# 6. Real case study: confirming three rules on one ticker (exact conditions withheld)

Intraday research on a single 3× leveraged semiconductor ETF. **The exact rule conditions are not disclosed.** This document shares the process, the numbers, and the lessons.

## Scale
- 358 older rules re-tested, 75 hypothesis cards (codifying discretionary trades), 26 machine-learning experiments, 77,220 combinations in an automated search.
- Data: ~2 years of 1-minute bars (later extended to 8 years from another source). Round-trip cost 0.08–0.15%.
- Every failure was kept in the ledger.

## The three confirmed rules
| Rule | Character | Role |
|---|---|---|
| A | On trending days, join the trend after a pullback bounce | Baseline (every new rule had to beat it) |
| B | Direction change of a trend indicator | Live signal together with A (whichever fires first) |
| C | Trend-following around a smoothed price line | Reference signal only |

### Rule A performance (2 years, cost 0.08%, fills on 1-minute bars)
| Period | Trades | Win rate | Per trade | Total R | Account at 3× (compounded) | Max drawdown |
|---|---|---|---|---|---|---|
| Year 1 | 77 | 40% | −0.06% | −2.7R | −21% | −41% |
| Year 2 | 87 | 55% | +0.54% | +29.8R | +246% | −21% |
| Total | 168 | 48% | +0.23% | +25.0R | +149% | −41% |
- 95% interval for the mean: −0.05% to +0.52%. 15 of 25 months profitable.
- **Most of the profit came from one regime (a strong bull market).** No way was found to tell good years from bad ones in advance.

## How the rules were confirmed
1. **Baseline first**: Rule A was frozen as "the benchmark that is never modified." New rules were designed separately, not as tweaks of A, and compared to it.
2. **Re-run under real conditions**: 24 variants were tested with the actual venue's costs, limit-order fills, one trade per day and intraday exits. One passed — and only thinly (+0.5R in the first six months, i.e., one stop-loss away from failing). Decision: watch at least 40 new trading days before going live.
3. **The tuning trap**: tuning B across 48 combinations gave +48R for the table's #1. Picking the pre-registered way (best 6-month lower bound each month) gave −5.7R — FAIL. B was kept in its untuned original form.
4. **Autopsy of losing trades**: of 438 trades (first signal of the day from the three rules), C appeared in most losing streaks of 3+. C was demoted to reference only.
5. **Live test**: a dashboard computed and drew signals in real time, and a very small live account was traded. The author's own discretionary calls were logged with one-click buttons and scored side by side with the rules.

## What broke when expanding to many tickers
- Rule A with the same numbers on 85 US stocks: **−0.14% to −0.23% per trade**, worse than 94.5% of random-entry runs.
- The author's favorite discretionary pattern (a retested double bottom), codified and run on 85 stocks: +0.01% before costs — below random entries (+0.10%).
- Conclusion: **a rule confirmed on one ticker in one regime may be a rule for that ticker in that regime only.** Re-judge on other tickers and periods before expanding.

## Ten lessons
1. Fix a baseline first and never modify it.
2. Re-run under real costs and fills — most edges vanish.
3. Picking the table's #1 is an illusion. Pre-register how you pick.
4. Passing by one or two stop-losses is "watch," not "pass."
5. If profit is concentrated in one regime, split by year.
6. Collect your losing trades — they reveal which rule causes the streaks.
7. Human judgment is context, not shape. Strip the shape out and the edge can disappear.
8. Machine learning predicts volatility better than direction.
9. Single-ticker rules can break on many tickers.
10. Zero passing rules is still progress when the records are kept.
