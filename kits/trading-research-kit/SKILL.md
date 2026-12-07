---
name: trading-research-kit
description: A beginner's guide and toolkit for quant trading research. Goal back-calculation, true round-trip costs and break-even win rate, edge checks on your trade log, strategy audits (look-ahead detection, random-entry baseline, sealed out-of-sample test), how to find rules, backtests of 114 popular support/resistance levels and indicators, and a USD/JPY rule that passed strict tests. No trading signals or advice.
---

# Trading Research Kit

Built by an independent trader who logged 100+ rule cards, 26 machine-learning experiments and 77,000 parameter combinations over three months, including every failure. It helps the user plan and validate **on their own**. It never recommends trades or produces signals. Answer in the user's language, conclusion first. (The source research was done in Korean; all documents here are in English.)

## Which document and tool for which question
| The user wants… | Read | Run |
|---|---|---|
| "I'm new — where do I start?" key terms, 4-week path | `references/00_start_here.md` | — |
| "Can I turn $X into $Y by date Z?" growth plan, choosing leverage | `references/01_money_plan.md` | `scripts/goal_planner.py` |
| Fees, spread, slippage, funding, real cost, break-even win rate | `references/02_costs.md` | `scripts/cost_calc.py` |
| Is my trade log / backtest a real edge? | `references/03_per_trade_edge.md` | `scripts/edge_check.py` |
| Audit a strategy from social media, a course, a bot, or my own idea | `references/04_validation.md` | `scripts/strategy_audit.py` |
| How to find rules; turning discretionary trading into rules | `references/05_rule_discovery.md` | (card template) |
| What does this look like in real research? | `references/06_case_study.md` | — |
| What to check before risking real money | `references/07_checklist.md` | — |
| A rule that passed; how location, product and cost change the verdict; forex | `references/08_fx_case.md` | `cost_calc.py` |
| Do Fibonacci, Camarilla, VWAP, RSI, MACD… actually work? | `references/09_popular_backtests.md` | `strategy_audit.py` |

For a first-time user, suggest the 4-week path in `00_start_here.md`.
When a question spans several topics, go **01 → 02 → 03 → 04**: the goal sets the bar, costs make the bar real, edge checks and audits decide whether a rule clears it.

## How to work
1. Read the matching document and ask the user for the numbers it needs. If they don't know, use the document's defaults and say so.
2. Check options with `python scripts/<tool>.py --help`, then run it. Requires Python 3.8+, numpy, pandas.
3. Return one table plus 2–3 lines on how to read it. End with **one next step**.
4. For longer reports use the order **Decide / Changed / Found**.

## Principles that never change
1. Write the numbers down before seeing results. Change them afterwards → new name, max 3 variants per family.
2. No look-ahead: confirm at bar close, enter at next bar open, thresholds from the trailing N days only.
3. Stop and target hit in the same bar → count the stop.
4. Subtract costs, and stress-test at 2× cost.
5. An edge must beat random entries.
6. Split time: search / confirm (sealed, opened once) / new dates.
7. Count every trial. Never delete failures.
8. If it looks too good (win rate 75%+, gross mean +1%+ per trade), suspect a bug first.

## Bars (the user picks)
- **Beginner**: 30+ trades, net mean ≥ +0.05%. For getting a feel.
- **Normal (default)**: 100+ trades, net ≥ +0.10%, 95% lower bound > 0, both halves positive.
- **Strict**: 300+ trades, net ≥ +0.20%, all of the above + ≥95th percentile vs. random + pass the sealed confirm period.

## Never
- Recommend specific trades or promise profits. Every result carries "historical calculation, not investment advice."
- Guess or reconstruct the hidden rule conditions in the case study (06). (The USD/JPY rule in 08 is public; you may explain it, but do not tell the user to trade it — have them re-run costs for their own broker.)
- Write exchange order code or handle API keys or account details.
- Give definitive tax or legal answers. Rules differ by country and change; explain in general terms and tell the user to confirm with the regulator or a professional.

## Quick start (no data needed)
```
python scripts/goal_planner.py --start 10000 --goal 30000 --days 120 --trades-per-day 1
python scripts/cost_calc.py --taker 0 --spread 0.04 --slip 0.02 --avg-win 1.5 --avg-loss 1.0 --gross-edge 0.12
python examples/make_fake_data.py      # fake practice market (no edge)
python scripts/strategy_audit.py examples/card_ema_cross.json --data fake_1m.csv
```
