# 1. Growth plan: work backwards from the goal

## In one line
Don't start from "I want to make $X." Start from **"what per-trade return does that require, and do I have a validated rule that delivers it?"** Without the rule, the plan is a wish.

## Steps
1. Write down **goal, deadline, starting balance**. Convert the deadline into **trading days** (exclude market holidays).
2. Set a realistic **number of trades per day** — how often your rule actually fires, not how often you'd like it to.
3. Run `scripts/goal_planner.py`. For each combination of net return per trade × leverage you get the **chance of reaching the goal in time** and the **chance of a −50% drawdown along the way**.
4. How to pick from the table:
   - Drop any leverage where the halving chance exceeds the reach chance (marked ⚠).
   - Choose among cells with halving chance ≤10% (beginner), ≤5% (normal), ≤3% (strict).
5. The "net per trade" of the chosen cell becomes **this plan's passing bar**. Don't commit serious money until you have a rule above it.

## From the real research (amounts generalized)
- Goal 4.55× the starting balance in ~150 trading days (7 months), 3 trades/day, 55% win rate, 1% stop:

| Net per trade | 3× | 4× |
|---|---|---|
| +0.15% | reach 72% · halve 6% | reach 85% · halve 24% |
| +0.20% | reach 93% · halve 3% | reach 97% · halve 15% |

- The same goal in 3 months: every cell was 0–2%. **Shorten the deadline and "unlikely" becomes "impossible."**
- Raising leverage raises the **halving chance faster** than the reach chance (+0.10% at 5×: reach 67% vs. halve 66%).
- At the same edge, **higher win-rate rules draw down less** (+0.15% at 3×: 45% win rate → 23% halving vs. 65% win rate → 0.7%).

## Position size
- Size by **stop distance**, not by leverage: risk per trade = account × r% (start at 0.25%, later 0.5%); position = risk amount ÷ stop distance.
- Two stops in a row in one day → done for the day. Trade small for the first 30 trades, review them with `edge_check.py`, then size up.

## Decide the fork in advance
Write down, before seeing results: "If no rule passes by ___, I will (extend the deadline / not deposit / change approach)." As deadlines approach, everyone is tempted to loosen the bar.

## US-specific notes (verify current rules yourself)
- Frequent day trading in a US margin account is subject to FINRA's pattern-day-trader rule (historically a $25,000 minimum equity). Check the current rule with your broker before planning several trades a day.
- Short-term gains are generally taxed differently from long-term gains, and some products (e.g., certain futures) have their own treatment. Model after-tax returns with a tax professional; this kit does not.

## What this math cannot see
It assumes independent trades. Real losing streaks cluster, and large orders slip more. Assume real drawdowns are bigger than the table.
