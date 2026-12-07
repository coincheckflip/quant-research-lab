# 7. Checklist: before you put real money in

## A. Someone else's strategy (social media, course, bot) — 10 questions
1. How many trades? (Under 30 → can't judge.)
2. Only one market regime (a few days of a crash, a one-year bull run)?
3. Are commissions, spread and slippage subtracted?
4. Is the signal confirmed after the bar closes?
5. Were thresholds chosen after looking at the full-period results?
6. Does it beat random entries? (In a bull market, random longs also win.)
7. Do the rules change every few days? (Then the track record mixes many strategies.)
8. Are max drawdown and longest losing streak disclosed? Is there a drawdown kill switch?
9. Are failed tests disclosed too?
10. Was it confirmed on unseen data or a live forward record?
→ Three or more "no / don't know" answers: no money until it's audited.

## B. Your own rule, before going live
- [ ] Numbers written on a card before seeing results (`05`)
- [ ] Zero look-ahead mismatches (`04`)
- [ ] Costed with near-real round-trip cost, ≥ 0 at 2× cost (`02`)
- [ ] ≥95th percentile vs. random entries (`04`)
- [ ] Mean per trade above your goal's bar, 95% lower bound > 0 (`01`, `03`)
- [ ] Holds up by half, by year, long vs. short
- [ ] Opened the sealed confirm period once — and passed
- [ ] Paper trading: 20+ trading days and 40+ trades with mean > 0
- [ ] Start at 0.25% risk per trade; stop for the day after 2 consecutive stops
- [ ] A pre-decided fork (what you'll do if nothing passes by a date)
- [ ] Taxes, broker/exchange rules and legal status checked for your country (in the US, e.g., pattern-day-trader rules and the tax treatment of your product)

## C. While live
- Log time, price, reason and stop for every trade; run `edge_check.py` every 30 trades.
- If live results are far below the backtest, suspect costs and fills first.
- If the mean of 30 live trades is below 0, stop and go back to paper trading.
