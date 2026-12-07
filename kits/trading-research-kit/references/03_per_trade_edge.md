# 3. What should your average return per trade be?

## In one line
Judge by **net mean per trade**, not win rate — and demand **evidence it isn't luck** (sample size, interval, split periods).

## Expected value
Mean per trade = win rate × avg win − (1 − win rate) × avg loss − round-trip cost
- 70% win rate with 0.3% wins and 1.0% losses loses money.
- 40% win rate with 2.0% wins and 1.0% losses makes money.
- So look at **win rate and payoff together**. Win rate is context; the mean is the verdict.

## Three bars (`scripts/edge_check.py --level`)
| Bar | Trades | Net mean per trade | 95% lower bound > 0 | Both halves positive |
|---|---|---|---|---|
| Beginner | ≥30 | ≥ +0.05% | not required | not required |
| Normal | ≥100 | ≥ +0.10% | required | required |
| Strict (used in the real research) | ≥300 | ≥ +0.20% | required | required |

- **≤ +0.10% is noise.** Even if it passes, label it "not tradable."
- If you have a money goal, the per-trade number from `01_money_plan.md` is your real bar.

## Before you believe the number
- **Cluster the 95% interval by date.** Several tickers signalling on the same day are effectively one bet.
- **Losing streaks**: at a 50% win rate, 7–8 losses in a row over 300 trades is normal. `edge_check.py` shows the chance your streak is just luck. If that chance is very low (<5%), the rule is probably regime-dependent.
- **Measure drawdown in R** (one stop = 1R). Aim for within −10R. At 0.5% risk per trade, that's −5% of the account.
- **Too good → suspicious**: win rate ≥75% or gross ≥ +1% per trade — look for logging errors or look-ahead first.

## Numbers from the real research
- One ticker, 2 years, 168 trades, +0.23% per trade, 95% interval −0.05% to +0.52%. Looked fine — but **year 1 was −0.06% and year 2 was +0.54%**: most of the profit came from one market regime.
- The same rule on 85 US stocks: −0.14% to −0.23% per trade, worse than 94.5% of random-entry runs.
- Lesson: one average is not enough. Slice by **year, ticker, and first/second half**.
