# 0. Start here: a beginner's guide to quant trading

The first step from "trading by feel" to **trading you can check with numbers**. No coding required — ask Claude in plain English and it runs the kit's tools for you.

## Eight terms you need
| Term | Meaning | Why it matters |
|---|---|---|
| Backtest | Running a rule on past data | You get to fail for free before risking money |
| Round-trip cost | Fees + spread + slippage for buying and selling | Eats most short-term profits |
| Mean per trade | Average net return of one trade | This, not win rate, is the verdict |
| R | Unit where one stop-loss = 1 | Lets you compare results across tickers and prices |
| Look-ahead bias | Using information you could not have had at that moment | The #1 cause of "90% win rate" screenshots |
| Overfitting | Tuning numbers until they fit the past | The #1 reason live results collapse |
| Random baseline | Comparing with entries at random times | In a bull market, buying at random also makes money |
| Sealed period | Data you did not look at while building the rule | The real exam. Opened once |

## A 4-week path
**Week 1 — Is my goal realistic?**
- Read `01_money_plan.md` and calculate the per-trade return your goal requires.
- Use `02_costs.md` to compute your broker's real round-trip cost.
- Output: one line — "I need ___% net per trade."

**Week 2 — Learn to doubt other people's strategies**
- Read `09_popular_backtests.md`: why 114 well-known indicators mostly lost money intraday.
- Score one strategy you've seen online with the 10 questions in `07_checklist.md`.
- Run the `strategy_audit.py` example on the fake market and watch it flag "INVALID (look-ahead)."

**Week 3 — Test one idea of your own**
- Write your idea as numbers on the card template in `05_rule_discovery.md` (before running anything!).
- Run `strategy_audit.py` on your data (free daily data works).
- It will most likely FAIL. That is normal. Write down why.

**Week 4 — Check your own trading and set live rules**
- Put your trade history into two columns (date, return %) and run `edge_check.py`.
- Read `06_case_study.md` and `08_fx_case.md`: why even a passing rule is not traded right away.
- Adopt sections B and C of `07_checklist.md` as your own live rules.

## What this kit does not promise
A money-making rule. The author has not yet put a winning intraday rule into live use. What you get is **how to avoid being fooled, fail fast, and keep records of failure**. That is where quant trading starts.
