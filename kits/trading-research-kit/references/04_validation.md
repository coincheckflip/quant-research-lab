# 4. How to validate a quant trading rule

## In one line
Validation means removing, one by one, every reason a result "looks good": **look-ahead → fills → costs → random baseline → periods → trial count.**

## Five gates
1. **Look-ahead check**: recompute the signal on data truncated at each bar; it must not change. `strategy_audit.py` does this automatically.
   - Common causes: `shift(-1)`, centered moving averages, thresholds set from full-period quantiles, using the day's high/low intraday, confusing bar start vs. bar end timestamps.
   - In the kit's self-test, a strategy that peeks 5 minutes ahead showed +0.24% net per trade and beat random entries 100% of the time — it passed every other gate. Only this check caught it.
2. **Fill assumptions**: enter at the open of the bar after the signal. Stop and target in the same bar → stop. Open gaps past a level → fill at the open.
3. **Costs**: subtract the round trip; must stay ≥ 0 at 2× cost (`02_costs.md`).
4. **Random baseline**: compare with entries at random times on the same ticker, same day, same side. Must be ≥95th percentile. Most long rules that "work" in a bull market vanish here.
5. **Three periods**:
   - Search: look as much as you want and fix the numbers.
   - Confirm: **sealed**. Only cards that pass search may open it, once per card. Change numbers afterwards and it can't be reused.
   - New dates: live paper trading. Final verdict.

## Extra checks (strict bar)
- No single ticker > 30% of profit.
- Still positive after removing the top few tickers.
- Holds up split by long/short, by year, and earnings days vs. other days.
- Compute both optimistic and conservative handling of a stop inside the entry bar. If they differ a lot, don't trust the result.
- For machine learning: beat models trained on labels shuffled within the same day.

## Run it
`python scripts/strategy_audit.py card.json --data prices.csv` → report in `audit_out/`. See SKILL.md for details.

## How to state the verdict
- `INVALID (look-ahead)`: don't report the numbers.
- `FAIL`: name the gate it failed and say whether the gross edge is near zero (no edge in the pattern) or it only failed on costs.
- `PASS`: let the human decide whether to open the confirm period. Even after passing, go to paper trading before real money.
