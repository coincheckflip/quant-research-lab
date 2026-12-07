# Session handoff — Binance futures instrument/strategy research

Date: 2026-10-18 (Asia/Seoul)  
Workspace: `C:\Users\user\Desktop\soxl-research`

## What the user wants

- Pause the prior SOXL-only research for now; investigate instruments suitable for frequent intraday trades on Binance Futures.
- Include individual equity contracts such as Micron (MU) and SanDisk (SNDK), not only crypto. Binance futures access is available to the user.
- The user has a small starting account and is considering 2–3x leverage. Treat leverage as a ceiling, size positions from stop risk, and prioritize filtering out poor setups over producing a trade every day.
- The key strategy objective is to participate in large one-directional moves or use exits that can stay in those moves. Develop an instrument screener and eventually alert/paper trading before any live automation.
- Think skeptically and avoid declaring an edge from a small or selected sample.

## Repository / safety context

- Read `CLAUDE.md` and `research/ml/README.md` during the session. The user’s latest direction pauses SOXL strategy work while the Binance instrument/strategy universe is explored; it does not discard the earlier SOXL research.
- No SOXL data, harnesses, monitor, historical logs, or prior experiment files were rewritten for this handoff. This handoff document is the only new cross-track summary.
- No exchange credentials or private endpoints were used. No orders were placed. All market/funding data requests were public/read-only.
- The earlier SOXL ML track (`research/ml/`) was untracked before the user clarified that it must be transferred too. Include that directory's experiment artifacts in the requested Git transfer; omit generated `__pycache__` files. The tracked SOXL research history is already part of the repository.
- This handoff covers both stages: SOXL research before the Binance pivot, and the Binance universe work after it. Read the SOXL map below before continuing either track.

## Earlier SOXL research — required handoff context

The SOXL research remains in this same repository and is part of the handoff, even though the active focus later moved to Binance. The records are in two layers:

1. **Legacy rule research and user-feedback work (tracked under `research/`)**
   - `research/scoreboard_list.txt` and `research/cards/y001_*.md` through `research/cards/y075_*.md`: individual tried rule definitions and pass/fail notes. Most tested patterns failed the strict gate or did not survive later periods. The records cover double tops/bottoms, VWAP pullbacks, one-way pullbacks, Aroon, opening-range, wick/volume filters, SOXX-derived signals, and variants motivated by user chart calls.
   - `research/eye/EYE_LOOP.md`, `research/eye/queue_eye.md`, `research/eye/feedback.md`, `research/eye/calls_features.md`, `research/eye/pc_batch_001/`: user chart/call workflow and the rules derived from it.
   - `research/decisions.md`, `research/log.md`, `research/queue*.md`, `research/runs*.jsonl`, `research/locks*.jsonl`: research decisions, completed-run records, queue and lock state. Read the dated instructions in `CLAUDE.md` before extending this older track.
   - The current legacy benchmark is the user's “②” VWAP pullback rule. Some prior EYE variants (notably y036/y044/y045) looked better in historical splits, but the cards and scoreboard record their sample, gate failures, date exposure, and reasons not to treat them as proven replacements. Do not elevate an exploratory pass to an approved strategy.

2. **Isolated SOXL ML track (`research/ml/`)**
   - `research/ml/README.md` defines the additive track, causal-information rule, chronological/purged splits, matched-random comparison, and no-promotion-without-forward validation. `experiment_log.csv` indexes ML008–ML024; ML001–ML007 are documented in their individual run folders. `setup_log.md` is an initial creation note and is stale as a status summary; use the run reports and experiment log for actual results.
   - ML001–ML007 explore SOXX-derived entry signals, execution, user chart levels, large-move prediction, exits, and whether shock events provide enough independent samples. They do not establish a robust winner over ②. ML001's Ridge signal had positive cumulative incremental R in the fixed historical holdout and 12-month walk-forward, but the per-trade effect was tiny, only 6/12 walk-forward months were positive, the strict legacy gate passed only 2/6 checks, and substantial downside drawdown remained. It is a research result, not an approved rule. Market-open and signal-close limit execution were nearly identical at equal 0.08% round-trip costs; OHLC touch fills omit queue position and can be optimistic.
   - ML008–ML019 test trend exits, shock direction/logistic models, retest breakouts, partial runners, ATR trails, trend-pullback selection, purging, and compression breakouts. The run reports/log record each failure and reason. Positive results in selected intervals did not hold across the frozen periods, matched-random checks, or later exposed-date checks; the TCN/deep-learning stage was not justified by the sparse independent shock-event count.
   - ML020–ML024 test SOXX local-support reclaim, its fixed-rule matched-random control, structure exits, limit execution, and VWAP/30-minute trend alignment. ML020's logistic model selected no trades. ML021's fixed rule was the strongest observation (hold increment +4.62R over ②; only 4.4% of matched random portfolios equaled/exceeded it), but the development mixed portfolio was −0.32R versus ② and validation/hold block-bootstrap intervals included zero. It fails the strict gate. ML022 found the structure exit weaker than fixed brackets; ML023 found no material limit-fill advantage; ML024's filter also failed the development/matched-control/bootstrap gates.
   - ML025 (`research/ml/runs/ML025_support_forward/`) is only a readiness check. As of 2026-10-18, no complete common SOXX/SOXL session strictly after the frozen 2026-10-16 cutoff was available; no forward performance was evaluated.
   - The test periods used in ML are historical/exposed: train 2024-10-03–2025-09-30; development/validation windows vary by run and are explicitly specified in each `config.md`; several runs use 2025-10-01–2026-06-30 for development/validation and 2026-07-01–2026-09-22 for holdout. Some later runs split development and validation separately. Recent data through 2026-10-16 were already inspected elsewhere in the repository. Always follow the exact run's config; do not call any of these dates untouched forward data.
   - All individual reports, frozen configs, scripts, trade-level outputs, metrics, bootstrap files, and run logs are in `research/ml/runs/ML001_*` through `ML025_*`. Preserve them as immutable historical artifacts. Add future studies in new run folders and append new log rows only under the rules in `research/ml/README.md`.

**SOXL conclusion at handoff:** no researched alternative has been established as a strict, robust winner over rule ②. The user's high-priority objective remains finding entries or exits that capture/survive large one-way moves, but the experiments so far show regime dependence and weak independent evidence. Keep SOXL paused while conducting the requested broader instrument search; if resuming later, prioritize untouched forward data and use the historical artifacts above as context, not as a fresh test set.

## Research completed

1. Expanded the instrument screen to US individual equity and ETF perpetuals. BIN002 covers semiconductors, broad ETFs, and selected US growth/large-cap equities. It showed that Q2/Q3 30-minute momentum results were often regime-dependent.
2. Ran the same frozen 30-minute opening momentum / 3-hour hold rule on 27 equity/ETF contracts for Oct 1–16 (12 trading days each in most cases). Before costs, top sample means were COIN +0.812%, SNDK +0.770%, MU +0.670%, AMD +0.598%. This is only a cross-sectional diagnostic: it is a short period, with many symbols examined, and excludes fees, funding and slippage.
3. Designed a more targeted opening-range continuation rule and evaluated it across the BIN002 US-equity pool, using 5-minute OHLCV and actual historical Binance funding settlements. Q2, Q3, and Oct are reported separately. Added hypothetical 0.10% and 0.20% round-trip fee-plus-slippage scenarios because actual account fees/fill impact were not available.

## Current best research candidates, not approved strategies

After the fixed ORB rule and 0.20% assumed round-trip friction plus historical funding:

| Candidate | Q2 | Q3 | Oct 1–16 |
|---|---:|---:|---:|
| SNDK + wide trailing exit | +0.286%/trade (n=16) | +0.454% (n=16) | +0.544% (n=4) |
| MU + fixed 2R exit | +0.204%/trade (n=19) | +0.399% (n=21) | −0.207% (n=2) |

The opening-range setup: 09:30–09:45 ET range; after 09:45, first completed 5-minute close beyond the range, with VWAP and QQQ relative-strength confirmation, same-time-slot volume at least 1.5x prior 20-session median, and price no more than 1.5 ATR from VWAP. Entry next 5-minute open; 1.25 ATR initial stop, reject stop distance above 1.8%; compare fixed 2R, partial + trailing, and whole-position 2.5 ATR trailing after +1R; close by the session end.

**No strategy passes a strict validation gate.** Daily-block bootstrap intervals for SNDK and MU cross zero, samples are small, and symbols were preselected from earlier screens. Oct was already examined for other signals and is not a clean untouched test now. The reported confidence intervals are nominal and not adjusted for the number of symbols/exits tried. Current recommendations are only to prioritize SNDK for paper testing and MU as a comparison candidate; neither is ready for live trading or automated orders.

## Proposed screener/risk design

- Use current Binance contract metadata to require an active TradFi perpetual in `TRADING` status; refresh leverage tiers, tick/step size, funding interval and product availability.
- For US equities/ETFs, evaluate signals only in US regular hours. Require live spread/depth, clock-slot relative volume and index/sector agreement. Reject if estimated costs are large relative to stop risk or event policy is unresolved.
- At most one open position across correlated semiconductors; no averaging down; “no signal” means no trade.
- Start alert-only and paper trade. Proposed initial risk is 0.25% of equity per trade, with 0.50% only as a separate stress variant. Size by `notional = equity × risk fraction / (stop fraction + estimated cost fraction)`, not by filling 2–3x leverage.
- Historical order-book depth, realistic limit-order fill/no-fill behavior, account-specific fee tier, and market-impact slippage have not been tested. Those are required before execution automation.

## Key artifact map

- `research/binance_universe/BIN001_report.md` — initial crypto/gold/market screen.
- `research/binance_universe/BIN002_equity_screen/` — expanded US equities/ETF historical screen and outputs.
- `research/binance_universe/BIN003_forward_report.md` — MU/SNDK/NVDA opening-momentum forward check; trade and summary CSVs alongside it.
- `research/binance_universe/BIN004_small_account_filter_design.md` — proposed instrument gates, risk sizing and opening-range hypothesis.
- `research/binance_universe/BIN005_broad_forward/BIN005_report.md` — 27-symbol October momentum comparison, including output CSVs and script.
- `research/binance_universe/BIN006_opening_range/BIN006_orb_exit_study.py` — ORB signal, exits, funding and cost scenario code; outputs are `BIN006_trades.csv` and `BIN006_summary.csv`.
- `research/binance_universe/BIN007_full_universe/BIN007_report.md` — full-pool results and current conclusion.
- `research/binance_universe/BIN007_full_universe/BIN007_summary.csv` — per-symbol/period/exit metrics.
- `research/binance_universe/BIN007_full_universe/BIN007_trades.csv` — individual trades.
- `research/binance_universe/BIN007_full_universe/BIN007_candidate_robustness.csv` — bootstrap interval, drawdown and loss-streak summary for SNDK/MU variants.

## Current next step

Keep the strategy and candidate pool frozen. On genuinely later dates, collect alert-only/paper signals and actual entry-time order-book/spread data for SNDK and MU plus NVDA/QQQ controls. Compare next-open marketable execution against a breakout-level limit that can remain unfilled, charging fees, funding and slippage. Reassess after sufficient observations; do not tune thresholds on the October results.

## Official references used

- Binance TradFi index/mark-price FAQ: https://www.binance.com/en-KZ/support/faq/detail/fe7dcdf24f1943d98b368f5f9f744398
- Binance TradFi instruments: https://www.binance.com/en/academy/articles/tradfi-assets-you-can-trade-on-binance-futures
- Binance USDⓈ-M Futures market data docs: https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data
- Binance futures fee FAQ: https://www.binance.com/en-NG/support/faq/detail/360033544231
- NYSE hours/calendar: https://www.nyse.com/trade/hours-calendars
