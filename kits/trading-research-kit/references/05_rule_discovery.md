# 5. How to find trading rules

## In one line
"Test lots of things and pick the best" is an illusion. **Write the numbers on a hypothesis card first, count every trial, and pre-register how you'll choose.**

## Hypothesis card (fill in BEFORE seeing results)
```
Name: (family_v1)              Family: (group of related ideas)
Source / reason: (my discretionary trade log, a course, a paper, a social post …)
Rule in one line:
Entry conditions (with numbers):        Side:          Time window:
Stop:        Target:        Max hold:       Max per day:
Cost: ___% round trip           Periods: search ___ to ___ / confirm ___ to ___ (sealed)
Pass criteria: (gates in 04_validation + your target per-trade %)
What I may change after seeing results: nothing (changes = new name, max 3 per family)
```

## Where ideas come from (in the order the real research used them)
1. **Your own trade log**: record time, price, reason and stop for every trade (a one-click button on your chart helps). After 30–40 trades, break your reasons into numbers (wick ratio, volume multiple, distance between lows …).
   - Caution: a human eye reads context, not just a shape — the type of day, quality of volume, what related stocks are doing, patience. A rule built from the shape alone must first be checked for **overlap with your actual entries** (in the real research it overlapped 0 of 4).
2. **Evening quiz**: show yourself yesterday's chart only up to a chosen time, answer "long / short / wait, and why?", then reveal what happened → turn the reasons into cards.
3. **Courses, social media, bots**: card only the parts you can turn into numbers. Never use advertised performance as evidence.
4. **Automated search**: combine building blocks (entries, filters, exits) at scale. Always pre-register **how you will pick** (e.g., each month, the combo with the best lower confidence bound over the prior 6 months).
   - Real example: the best of 48 combos in a table showed +48R. Picking the pre-registered way each month gave −5.7R. **Picking the table's #1 is an illusion.**
5. **Machine learning**: predicts volatility (a big move is coming) far better than direction. In the real research: volatility AUC 0.79, direction AUC 0.50. Use it for filters and exits before entries.

## Count your trials
- Every card run adds one line to the ledger, pass or fail. A tweaked variant counts as one more trial.
- The more trials, the higher your effective bar must be (throw enough darts and some will hit by luck).
- Never delete failed cards. Keep them in an archive you can revisit if the market regime changes.

## From one ticker to many
- A rule confirmed on one ticker can break across many (`06_case_study.md`).
- Principles for going multi-ticker: **one set of numbers** for every ticker; express thresholds relative to each ticker's normal movement (ATR, same-time-of-day volume over the last 20 days), not fixed %; split tickers by lottery into development and validation groups; when many signals fire on the same day, choose by a pre-set order and cap concurrent positions.
