# ML001 entry search: frozen first-pass specification

Run window started 2026-10-17 (Asia/Seoul). This run is an isolated historical research experiment. It does not write to the repository harness, logs, monitor, or strategy files.

## User decisions

- Signal/features are calculated on SOXX completed 5-minute bars; all orders, stops, exits, and P&L use SOXL 1-minute bars.
- Primary assumed round-trip cost: 0.08%, matching passive maker entry (0.02%) plus taker exit (0.06%). Compare next-minute market entry using 0.12% order-type cost and also show common 0.08% sensitivity. Show a 0.16% limit-fee stress with fills and exits held fixed.
- Do not impose a daily trade cap. A new candidate is accepted only when there is no open position or unexpired pending order. Multiple sequential trades per day are permitted.
- Compare a SOXL limit at the signal-bar SOXL close, valid for five minutes, with next-minute market open.

## Candidate events and features

Every completed, aligned SOXX/SOXL 5-minute bar between 10:00 and 14:30 ET generates two candidate events (long and short). The 18 predictors are contemporaneous SOXX-only values: time, close-vs-session-VWAP, returns over 1/3/6 bars, candle body/range/body-to-range, upper/lower wick fractions, 6-bar directional-color count, distance from session extremes, 6-bar range, and volume vs prior six completed bars. Missing values are median-imputed from training data only. Features do not use SOXL outcomes or future bars.

## Outcome and execution

The label is net realized R for each independently simulated candidate: limit at the corresponding SOXL signal 5-minute close, 5-minute expiry; stop reference is the SOXL signal 5-minute low (long) or high (short), clamped to 1.5%-2.5%; target is +3%; maximum hold is 120 minutes, flat by 15:55 ET; stop wins when stop and target touch in the same 1-minute bar. Candidate stops wider than 2.5% or on the wrong side are invalid. If a limit is touched intrabar rather than being marketable at the minute open, the primary simulation applies a worst-plausible fill-bar ordering: a touched stop counts, but a target reached in that same bar is not credited. An optimistic same-fill-minute sensitivity is also reported. Both limit simulations approximate fills from OHLC and may overstate passive fills.

## Chronological split and model choices

- Training: 2024-10-03–2025-09-30.
- Threshold development (already historically exposed): 2025-10-01–2026-06-30.
- Frozen historical hold (also already exposed to the repository): 2026-07-01–2026-09-22. Use once for this experiment; not prospective evidence.
- Labels include every candidate event: a filled and valid trade receives its realized net R; an unfilled or risk-invalid candidate receives 0. The simulation forces positions flat each session, so no outcome window crosses a date-based split boundary. The training imputer/scaler and models are fit only on training dates.
- Models: ridge regression with fixed alpha=10; L2 logistic regression with alpha=10 that estimates P(net R>0) and converts it to expected net R using training-only conditional means; and a depth-2 regression tree implemented with deterministic greedy squared-error splits. No hyperparameter search.
- Threshold: on the development period, test only the fixed prediction percentile cutoffs 50%, 60%, 70%, 80%, 90% over all signal candidates (including unfilled/invalid). Select the cutoff with the highest total R under chronological non-overlapping portfolio replay, requiring at least 20 filled trades. Freeze separately for each model before the hold period. Retain metrics for all five cutoffs.
- Threshold scores and selected events include unfilled and risk-invalid candidates; these consume their five-minute pending-order interval and add no trade. Hold evaluation reports the frozen cutoff without retuning, plus 200 seeded random-rank controls drawn from the same hold event stream. Also report control replicates with the same filled incremental trade count where available.

## Interpretation gate

This is a discovery exercise, not a promotion decision. A candidate does not “beat ②” unless it has positive incremental net R versus a same-cost, same-fill, non-overlapping SOXX-computed ② comparator on development and hold, and its hold incremental trade count and mean R are positive. The repository’s legacy D gate (≥1.3x the official ② count, total R ≥+25.9R, ≥50% win rate, mean R>0, positive at 0.30% cost, max drawdown ≥−8R) is evaluated over the full D period for context, but the old 0.15% harness and SOXL-signal count are not silently redefined as ML thresholds. No complete untouched forward period is available in these files.

## Known limitations

The full repository history has been extensively searched. “Development” and “hold” here are chronological, but neither is a new untouched ML test. One-minute OHLC cannot prove queue priority for limit orders. Independently generated candidate labels can overlap in time; portfolio replay enforces single-position execution.
