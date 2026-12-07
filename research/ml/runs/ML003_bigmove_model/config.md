# ML003 — SOXX-based SOXL one-way move selection

Status: frozen exploratory model study. The active user objective to continue ML on capturing one-way moves supersedes the repository's older date-limited EYE-only session preference for this ML track. Existing EYE, ML001, ML002, strategy, and log files are read-only.

## Target and trade

Every aligned completed SOXX 5-minute bar in 10:00–14:30 ET produces a long and a short candidate. Features are the frozen 18 contemporaneous SOXX values from ML001: time, side, VWAP distance, 1/3/6/12-bar returns, candle body/range/body ratio/wicks, directional colors, distance from session extremes, 6-bar range, relative volume, and 6-bar ATR proxy. No SOXL outcome or future bar enters the features.

Entry is at the next SOXL 1-minute open. Use a fixed 2.5% stop, +5.0% target, 150-minute maximum hold, 15:55 ET flat, 0.08% round-trip cost, stop-first same-minute ordering, one open position, no daily trade cap. This bracket and horizon are frozen from the one-way objective and the observed case's >120-minute duration; they are not tuned on development or hold outcomes.

Each candidate is fully replayed. Regression labels are realized net R using initial risk 2.5%. The logistic model predicts whether the +5% target is reached before the −2.5% stop, then maps that probability to training-only mean net R for target-first versus all other outcomes. Models: ridge alpha=10, L2 logistic alpha=10, deterministic depth-2 tree. Imputation and scaling fit on training dates only.

## Splits and selection

- Train: 2024-10-03–2025-09-30.
- Development: 2025-10-01–2026-06-30. Only this period selects a score quantile from {50, 60, 70, 80, 90} using baseline-first incremental net R, with at least 20 filled added trades and positive incremental mean R.
- Frozen historical hold: 2026-07-01–2026-09-22. Apply the frozen model and quantile once; do not retune.
- 2026-09-23 onward is excluded from all model fitting, threshold choice, and this run's score. The user-highlighted 2026-10-15 ET case is not validation data.

Comparator is the repository's SOXX-computed ② signal replayed with the same fixed bracket, next-minute market fill, cost, and position constraint. This is explicitly a same-exit signal comparator, not the official ② strategy's native stop/target result. Report baseline, ML-only, and baseline-first combined/incremental outcomes separately. Random controls match the ML added-trade counts by direction and 30-minute signal-time bucket.

## Promotion interpretation

This run can identify a research candidate only if its frozen holdout adds positive net R and positive mean R against the same-bracket comparator, with control evidence reported. Hold dates have been explored by other repository work, so even a positive result is not untouched prospective proof. Do not use the already exposed new-date interval to promote the rule. A TCN is not attempted unless simple models show repeatable chronological OOS signal.
