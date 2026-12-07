# BIN003: US-equity perpetual forward check

## Purpose

This expands the Binance Futures instrument search beyond crypto and gold to include single-name US equity perpetual contracts, especially semiconductor names MU and SNDK. It checks whether the exploratory 10:05 ET opening-momentum observation from BIN002 persisted on dates held out from that screen.

## Frozen rule

- Universe: `MUUSDT`, `SNDKUSDT`, `NVDAUSDT`.
- At 10:05 ET, calculate the 30-minute return from the 09:35 ET close through the 10:00–10:05 ET bar close.
- Go long if positive and short if negative.
- Enter at the next 5-minute bar open (10:05 ET) and exit at the close of the 13:00–13:05 ET bar.
- One trade per symbol per US trading day; no leverage, fees, funding or slippage included.
- Forward sample: 2026-10-01 through 2026-10-16. There are 12 US trading days in this interval.

## Forward results

| Contract | Trades | Positive trades | Mean gross return/trade | Median | Sum of trade returns |
|---|---:|---:|---:|---:|---:|
| SNDKUSDT | 12 | 66.7% | +0.770% | +0.959% | +9.235 percentage points |
| MUUSDT | 12 | 58.3% | +0.670% | +0.774% | +8.038 percentage points |
| NVDAUSDT | 12 | 50.0% | −0.060% | −0.002% | −0.719 percentage points |

These are gross directional returns on the contract price, not compounded account returns. They do not establish a tradable edge: the sample is only 12 trades per symbol and multiple candidates/periods were screened before the rule was selected.

## Comparison to the discovery period

BIN002 used the same broad opening-momentum idea in US regular trading hours, with the 3-hour horizon, over 2026 Q2 and Q3. For the specifically selected names:

| Contract | Q2 mean (n) | Q3 mean (n) | Oct 1–16 mean (n) |
|---|---:|---:|---:|
| SNDKUSDT | −0.522% (59) | +1.275% (64) | +0.770% (12) |
| MUUSDT | −0.841% (59) | +0.338% (64) | +0.670% (12) |
| NVDAUSDT | −0.024% (61) | +0.335% (64) | −0.060% (12) |

The positive SNDK and MU forward readings are directionally encouraging, but Q2-to-Q3 sign changes and the tiny forward sample make these exploratory only. The forward check does not justify selecting either contract for live trading.

## Market structure and limits

Binance lists MUUSDT and SNDKUSDT as TradFi perpetual contracts; its announcement states they were launched on 2026-04-07 with up to 10x leverage. Binance documents special index/mark-price handling outside the underlying market's regular hours. This screen therefore evaluates only US regular trading hours and does not infer that the contracts behave like continuously traded spot equities.

The next research step should broaden the pre-registered candidate pool across semiconductors and liquid single-name equities, then freeze a rule and evaluate another untouched date block. Execution-aware simulations must add the applicable fees, funding, spread/slippage and contract-specific trading restrictions before any performance claim.

## Reproducibility files

- `BIN003_stock_forward_check.py`: frozen rule and public-data retrieval.
- `BIN003_oct_forward_trades.csv`: 36 individual trades.
- `BIN003_oct_forward_summary.csv`: per-contract summary.
- `BIN002_equity_screen/`: earlier expanded universe coverage and screen outputs.

## Sources

- [Binance announcement for MUUSDT and SNDKUSDT](https://www.binance.com/en-BH/support/announcement/detail/80549fadb3e447d1a859b8cedd0ccd69)
- [Binance TradFi index and mark-price FAQ](https://www.binance.com/en-KZ/support/faq/detail/fe7dcdf24f1943d98b368f5f9f744398)
- [NYSE 2026 trading hours and holiday calendar](https://www.nyse.com/trade/hours-calendars)
