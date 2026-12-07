# 2. Costs: what you can't afford to miss when trading for profit

## In one line
The enemy of short-term trading isn't the market — it's the **round-trip cost**. If your gross edge isn't at least 2× your cost, slightly worse fills take it to zero.

## What goes into a round trip
| Item | What it is | Commonly missed |
|---|---|---|
| Commission | Entry and exit, each. Market (taker) > limit (maker) | Stops are almost always market orders. Even with a limit entry, price the exit as market |
| "Commission-free" | Many US stock brokers charge $0 commission | You still pay the bid-ask spread, and fill quality varies by broker and order routing |
| Regulatory fees | Small per-sale fees on US stock sales | Tiny per trade, but they add up for very active traders |
| Spread | Gap between bid and ask | Several times wider at the open, after hours, and in thin tickers |
| Slippage | Market order fills worse than the quote | Largest exactly when your stop is hit in a fast move |
| Funding / financing | Perpetual futures funding, overnight margin interest | Paid only when you hold across the funding time / overnight |
| Gaps | Price jumps past your stop while the market is closed | Hold overnight and a "−1% stop" can become −5% |
| Basis | A derivative drifting from the underlying | When signals come from stock data but you trade another product |
| FX, transfers, taxes | Look small per trade but accumulate | Tax treatment differs by product and country. Confirm it yourself |

## Calculate it
- Break it down with `scripts/cost_calc.py`. Use the **round-trip total** as the cost in every backtest.
- For per-share or per-contract commissions, convert to % of position size first.
- Leverage multiplies cost on the account: 0.15% round trip × 3 = 0.45% of the account per trade.
- **Break-even win rate**: with 1.5% wins and 1.0% losses it's 40% before costs → 44.4% after a 0.11% round trip.

## Defaults from the real research (usable as-is)
- Research default **0.15% round trip**, stress test **0.30%**. A rule must stay ≥ 0 at the stress cost.
- Price costs by liquidity tier: very liquid tickers 0.05–0.10%, mid 0.15%, thin 0.2–0.3%. Judge thin names separately.
- Even when fees were only 0.03% round trip, adding spread and noise brought the real cost to 0.05–0.30%. **Never set your cost from the fee schedule alone.**
- Measure real spreads with small live orders or quote logs. Until then, use the higher number.

## Reading gross edge ÷ cost
| Ratio | Meaning |
|---|---|
| < 1× | Eaten by costs. Find a different rule rather than tweaking numbers |
| 1–2× | Thin. Slightly worse fills and it's zero |
| ≥ 2× | Survivable. Still re-run with measured costs |
