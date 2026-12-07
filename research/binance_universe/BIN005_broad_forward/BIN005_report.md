# BIN005: broad US equity / ETF cross-sectional check

## Frozen test

BIN003's rule was applied unchanged to the 27-symbol US-listed equity and ETF pool previously screened in BIN002. For each US trading day from Oct 1–16, 2026, the signal is the sign of the 09:35–10:05 ET 30-minute return. Entry is the next 5-minute bar open at 10:05 ET; exit is the 13:00–13:05 ET bar close. The maximum is one trade per symbol per date. INTC had one fewer eligible session because a required bar/time-contiguity condition failed.

This is a gross, equal-notional, per-trade directional return screen. It does not include fees, funding, spread, slippage, leverage, position sizing, or portfolio overlap. The individual signal outcomes are in `BIN005_oct_broad_trades.csv`; the complete per-symbol result is `BIN005_oct_broad_summary.csv`.

## Results

| Symbol | Trades | Hit rate | Mean gross return/trade |
|---|---:|---:|---:|
| COINUSDT | 12 | 66.7% | +0.812% |
| SNDKUSDT | 12 | 66.7% | +0.770% |
| MUUSDT | 12 | 58.3% | +0.670% |
| AMDUSDT | 12 | 66.7% | +0.598% |
| MSTRUSDT | 12 | 58.3% | +0.553% |
| HOODUSDT | 12 | 58.3% | +0.530% |
| TSMUSDT | 12 | 58.3% | +0.465% |
| AMZNUSDT | 12 | 75.0% | +0.441% |
| NVDAUSDT | 12 | 50.0% | −0.060% |
| TSLAUSDT | 12 | 33.3% | −0.484% |

Twenty-one of the 27 displayed means were positive before costs, so the list of winners is broad and the top ranks are especially vulnerable to sample noise and cross-sectional selection. The 12-day period is also short and has not tested other market regimes. The Oct 1–16 period was outside the Q2/Q3 archive, but the same period has now been inspected across the whole pool; it is no longer a clean untouched validation block for selecting among these symbols or for designing variants.

## Interpretation

The simple 30-minute continuation rule finds multiple candidates worth investigating, with SNDK/MU/AMD leading the semiconductor subset and COIN leading the broader set. It does not establish that these names offer a reliable daily edge. Among the high-ranked semiconductor names, Q2 and Q3 results changed sign for SNDK, MU, and AMD; therefore the early-session edge appears regime-dependent. A live scanner should not rank by this single sample's raw mean.

For the next research round, use a new rule (the opening-range continuation hypothesis documented in BIN004) on a later untouched date block. Keep the watchlist fixed before evaluation: SNDK, MU, AMD, NVDA, COIN, QQQ, and SPY. Treat the last three as comparison/control instruments, not presumed winners. Add current contract checks and realistic spread/depth/fees before evaluating entries. Compare fixed targets with a wide trailing exit to test the user's priority of capturing large one-way moves.

## Files

- `BIN005_broad_forward.py`: downloads public Binance 5-minute klines and applies the frozen test rule.
- `BIN005_oct_broad_trades.csv`: individual trade rows.
- `BIN005_oct_broad_summary.csv`: full ranking; ranking is descriptive only.
