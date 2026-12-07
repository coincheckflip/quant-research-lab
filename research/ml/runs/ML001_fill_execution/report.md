# ML001 — Market-open vs touched-limit backtest

Run date: 2026-10-17  
Decision question: how to execute a completed SOXX ② signal when trading SOXL.

## Decision

For the first ML candidate-event replays, use a **SOXL limit order at the just-completed signal 5-minute bar's close, valid for 5 minutes**. Keep next-minute market-open entry as the paired comparison. This is a provisional execution convention for ②-like completed-bar signals, not a claim that limit orders are generally superior.

The 5-minute signal-close limit matched the market entry trade count in the tested full period (34 vs. 34), had nearly identical results when both were charged 0.08%, and did better when applying the repository's order-type fees (0.08% passive limit entry + taker exit versus 0.12% taker entry + taker exit). A deeper session-VWAP limit improved mean R among fills but captured only 6–8 of 62 full-period signals and produced less portfolio total R. The 5-minute expiry is preferred because 5/15/30-minute expiries produced the same signal-close results here, while 5 minutes leaves fewer pending orders blocking later signals.

**Caveat:** OHLC “touched” fills assume execution at the limit whenever the 1-minute high/low reaches it. This ignores queue position, spread and partial fills, so the limit results may be optimistic. Keep market-open results in every later report and revisit the choice if quote/order-book or more conservative fill data become available.

## Frozen comparison

The pre-run assumptions are in [`config.md`](config.md); implementation is in [`backtest.py`](backtest.py). The code used only repository SOXX/SOXL CSVs and read-only monitor signal/data functions. It did not call a harness judge, write an existing log, or fit a model.

- 503 complete sessions overlapped in SOXX and SOXL data; 87 qualifying SOXX ② signal events were generated over the full available span.
- Signal features came from SOXX using the existing completed 5-minute `pull_at` logic. Every stop, target, fill and P&L used SOXL bars.
- Each style accepted the next chronological signal only when flat and without a pending order. Multiple sequential trades per day were permitted; positions did not overlap.
- Market orders entered at the next SOXL 1-minute open. Limit orders were placed at either the SOXL signal-bar close or SOXL session VWAP known at signal close; limit variants expired after 5, 15 or 30 minutes.
- The signal-bar SOXL low/high set the stop reference, using the monitor's 1.5% minimum and 2.5% maximum. Target was +3%; maximum hold was 120 minutes; stop won same-bar stop/target ties.
- Metrics are in [`metrics.csv`](metrics.csv). Filled trade rows for 0.08% and order-type fee cases are in [`trades_008.csv`](trades_008.csv).

## Results

### Historical pre-cut period (2024-10-03–2025-09-30)

These dates selected the first-pass fill convention. The six limit variants were ranked by total R as preregistered. A VWAP limit ranked highest with one trade (+1.95R), which is too small a sample to justify choosing it.

| Fill style | Fee | Trades | Accepted signals | Mean R | Total R | Sum of net trade returns |
|---|---:|---:|---:|---:|---:|---:|
| Next-minute market open | 0.08% equal fee | 13 | 56.5% | −0.328 | −4.27 | −8.79% |
| Signal-bar-close limit, 5m | 0.08% equal fee | 13 | 56.5% | −0.328 | −4.27 | −8.77% |
| Session-VWAP limit, 5m | 0.08% equal fee | 1 | 4.3% | +1.947 | +1.95 | +2.92% |

The market and signal-close styles both lost in this period. The single VWAP-limit winner is not reliable selection evidence.

### Repository full period (2025-10-01–2026-09-22)

This is a chronological follow-on to the pre-cut period, but the repository has already researched these dates. Treat it as historical confirmation for this fill comparison, not as fresh ML validation.

| Fill style | Cost case | Trades | Accepted signals | Mean R | Total R | Sum of net trade returns |
|---|---|---:|---:|---:|---:|---:|
| Next-minute market open | Equal 0.08% | 34 | 54.8% | +0.286 | +9.72 | +13.61% |
| Signal-bar-close limit, 5m | Equal 0.08% | 34 | 54.8% | +0.287 | +9.77 | +13.61% |
| Next-minute market open | Order-type 0.12% | 34 | 54.8% | +0.261 | +8.88 | +12.25% |
| Signal-bar-close limit, 5m | Order-type 0.08% | 34 | 54.8% | +0.287 | +9.77 | +13.61% |
| Session-VWAP limit, 5m | 0.08% | 6 | 9.7% | +0.400 | +2.40 | +4.02% |
| Session-VWAP limit, 15m | 0.08% | 7 | 11.3% | +0.621 | +4.35 | +6.94% |
| Session-VWAP limit, 30m | 0.08% | 8 | 12.9% | +0.412 | +3.30 | +5.36% |

At a common 0.08% cost, the signal-close limit's total-R advantage over market open was only +0.05R, with the same aggregate net return to the shown precision. Under the documented order-type fee schedule, the signal-close limit was +0.88R and +1.36 percentage points ahead. At common 0.16% cost, market and signal-close limit returned +8.05R and +8.10R respectively; the deeper VWAP variants returned +2.09R to +3.98R.

### Previously exposed recent dates (2026-09-23–2026-10-15)

Only two qualifying SOXX signals were present. Market and signal-close limit each took both and lost −2.11R at 0.08%; the VWAP limits filled none. This sample is too small and was already partly observed elsewhere in the repository. The incomplete 2026-10-16 session was excluded.

## Interpretation and limits

- **Entry price alone:** market-open and signal-close-limit results are almost indistinguishable at a common cost. There is no evidence here that waiting for the signal close materially improves price or expectancy.
- **Fee-aware execution:** a passive limit can be preferable when it truly receives maker fees and fills. In this run, the signal-close limit did not reduce trade count in the historical full window.
- **Deeper limit:** waiting for a retest of session VWAP cuts accepted entries substantially. Higher per-trade R on some subperiods did not offset the missed trades in total R.
- **Evidence strength:** 34 accepted full-period trades and 2 recent diagnostic trades do not establish a durable edge. The main comparison used SOXX signals, so its numbers should not be compared directly with the existing SOXL-signal ② benchmark figures.
- **Prospective check:** after freezing the signal, limit level, five-minute expiry, fee and risk/exit settings, compare both fill styles on complete newly collected sessions. The existing 2026-09-23–10-15 observations must not count as untouched forward evidence.

## Next ML replay convention

Use the signal-bar-close limit with a five-minute expiry as the provisional primary execution case, plus next-minute market open as a mandatory comparator. Charge 0.08% for limit and 0.12% for market in the order-type case, and show a common 0.08% sensitivity to isolate fill mechanics. Keep the account flat/pending-order constraint and do not impose a daily trade cap. No model was trained in this run.
