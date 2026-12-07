# 8. A rule that passed but was not adopted: USD/JPY overnight range breakout (FX-01)

One of the few rules that passed the strict bar. The author **did not trade it** — not because the rule was bad, but because of **the trading environment where the author lives** (available products, costs, account size). This document discloses the full rule, the numbers, and how the verdict changes in a different environment — including for traders in the US.

> Historical backtest, not investment advice. Before using anything here, re-run the costs with your own broker.

## The rule (exactly as pre-registered)
- Data: USD/JPY 1-minute bars (bid), Jan 2016 – Oct 2026.
- All times are **New York time** (daylight saving applied).
- **Range**: high and low from 20:00 to 22:59 the previous evening.
- **Orders**: at 23:00, a buy stop at the range high and a sell stop at the range low (OCO — the first fill cancels the other). One trade per day.
- **Stop-loss**: the opposite side of the range. No profit target.
- **Exit**: market order at 11:00 the next morning.
- **Variant V3** (chosen from 3 pre-registered variants using the first period only): skip the day if today's range is wider than the 80th percentile of the previous 20 days' ranges.
- Backtest cost: 1.0 pip spread/commission + 0.3 pip entry slippage + 0.3 pip stop slippage. Entry and stop in the same minute → stop.

## Results (R = one stop-loss. At 1% risk per trade, 1R = 1% of the account)
| Period | Original | V3 |
|---|---|---|
| First half: Jan 2016 – Jun 2021 | 1,392 trades, +0.057R (PF 1.12) | 1,070 trades, +0.070R |
| Second half: Jul 2021 – Sep 2026 | 1,284 trades, +0.136R (PF 1.29) | 995 trades, +0.159R |
| New dates: Sep 23 – Oct 9, 2026 (reference) | 12 trades, +0.222R | 10 trades, +0.326R |
- Random-entry 95% line: +0.032R → the original beats it in both halves.
- 20 of 22 half-years positive (original). Negative: H1 2019, H1 2026.
- ~250 trades a year (original) · 43% win rate · cumulative +256R · max drawdown −33R.
- Longs (dollar strength) did more than twice as well as shorts → may have ridden the 2016–2026 USD/JPY uptrend.

## Weaknesses (not hidden)
1. **Thin first-half edge**: +0.057R, t ≈ 1.6 (not statistically conclusive). Second half t ≈ 3.1.
2. **Regime dependence**: nearly all first-half profit came when the prior 60 days had moved more than ±2%. In sideways regimes, zero.
3. **Shift the range window later** and the second half stays positive but the first half disappears → it may simply have captured yen-weakness trends.

## Cost is everything: break-even
| Cost (spread / entry slip / stop slip, pips) | Original, 1st half | Original, 2nd half |
|---|---|---|
| 0 / 0 / 0 | +0.127R | +0.187R |
| **1.0 / 0.3 / 0.3 (base)** | +0.057R | +0.136R |
| 1.5 / 0.8 / 0.8 | −0.002R | +0.093R |
| 3.0 / 1.0 / 1.0 | −0.083R | +0.034R |
- First-half break-even: spread ≈ **2.2 pips**, slippage ≈ 1.15 pips. Second half: spread ≈ 5.1 pips.

## Why the author did not adopt it
- From the author's country (South Korea), the realistic product was **CME Japanese yen futures (6J)**. The tick is coarse (≈1.2 pips), so with 1 tick of slippage and $5 round-trip commission the original fell to +0.022R (first half) and +0.061R (second half). With 2 ticks, the first half went negative.
- Average stop risk on one 6J contract was about $240–300 → keeping risk at 1% required **$24,000–30,000 per contract**.
- The five-year compounding expectation dropped from 5.1× (spot FX costs) to 1.6–1.8× (6J costs) with −28% to −34% drawdowns. Same rule; **one tick of cost and a different product changed the verdict.**

## If you trade from the US
- US residents can trade spot USD/JPY through retail forex brokers regulated by the CFTC/NFA (with leverage limits). If your broker's spreads are tight at night, your costs may sit near the "base" row above. The one thing to verify: **between 20:00 and 11:00 New York time, are your real spread and stop slippage inside break-even (≈2.2 pips spread on first-half results)?**
- How to verify: place 20–40 small or demo orders, log the actual fills, compute the round trip with `scripts/cost_calc.py`, and find the closest row in the table.
- Spot FX lets you size in small units, so 1% risk is easy to hold even with a small account (no whole-contract problem as with futures).
- Still: zero edge in sideways regimes, and −0.2R in H1 2026. **Log at least 40 forward (paper) trades** before committing real money.
- Tax treatment of forex and futures gains in the US has its own rules — confirm with a tax professional.

## What this case teaches
1. Pre-register → max 3 variants → choose using the first period only → judge on the second. Follow that order and "pass" means something.
2. After passing, keep hunting for weaknesses: placebo tests (shift the time window), regime splits, cost sensitivity.
3. A rule's value depends on **where, with which product, at what cost** you trade it. **The same rule can be useless to one trader and useful to another.**
