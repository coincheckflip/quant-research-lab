# ML001 — Entry fill comparison preregistration

Frozen before running the comparison on 2026-10-17.

## Question

For the existing ② SOXX VWAP pullback/rebound signals, does entering SOXL at the next 1-minute open outperform waiting for a touched limit price, after accounting for missed fills and one-position-at-a-time constraints?

## Fixed assumptions

- Signals/features use SOXX 1-minute bars aggregated to completed 5-minute RTH bars, with the repository `soxl_monitor.pull_at` rule and its existing default signal parameters.
- A signal is known only when its 5-minute bar is complete. Orders begin at the next 1-minute bar start.
- All trade OHLC, stop/target fills and returns use SOXL bars. Target is +3%, maximum hold is 120 minutes, and the signal-bar SOXL low/high sets the stop reference. Stop distance follows the monitor's 1.5% minimum and 2.5% maximum; invalid/too-wide events are skipped.
- Primary round-trip cost requested by the user: 0.08%. First apply it equally to every fill style to isolate fill-price/missed-fill effects; also run a type-aware fee case using the repository's documented fee schedule (market entry + taker exit = 0.12%; passive limit entry + taker exit = 0.08%). Report a 0.16% common-cost stress case.
- Compare the next-minute market open with limits at (a) the SOXL signal-bar close and (b) the SOXL session VWAP at the signal close. For each limit reference, test fixed expiry at 5, 15 and 30 minutes. No price levels are selected after seeing results.
- Limit fill follows `lib_h.trade_limit`: a long fills if low touches the limit, a short if high touches it; if the bar opens beyond the limit favorably, fill at the open, otherwise at the limit. Unfilled orders expire with no trade.
- For each fill style, process SOXX signal events chronologically. While a position or limit order is active, ignore new signals. Once flat and with no pending order, accept the next signal. This permits multiple sequential entries per day and does not allow overlapping positions or pending orders.
- If stop and target are touched in one bar, count the stop first. Stop gaps fill at the worse of the open or stop. R is net return divided by stop distance.
- Selection: rank the six limit variants on the pre-cut period (2024-10-03–2025-09-30) by portfolio total net R; use per-trade mean R and fill rate as tie-breaking context. Compare the preselected winner with the market-open benchmark on 2025-10-01–2026-09-22. This later interval is repository-exposed historical data, so it is a temporal holdout for this comparison only, not untouched evidence. Dates from 2026-09-23 onward are diagnostic only because part was previously inspected; only complete sessions after the frozen date can count as prospective forward evidence.

## Limits

This tests fill mechanics on a fixed, existing signal, not a new signal edge and not an ML model. SOXX signals converted to SOXL execution are a new paired instrument replay; its baseline will not numerically equal the monitor's SOXL-signal ② benchmark. R-normalized total R is a research statistic, not an account-equity forecast.
