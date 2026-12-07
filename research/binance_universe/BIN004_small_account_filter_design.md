# BIN004: small-account instrument filter and strategy design

**Research status:** design proposal; not a live signal or an order system.  
**Market-data snapshot:** Binance public USDⓈ-M endpoints, 2026-10-17 17:38 UTC (Sunday).  
**Scope:** identify a daily intraday candidate pool for low account equity, using isolated 2–3x exposure as a ceiling rather than a target.

## Main finding

The investable universe should include single-stock and ETF TradFi perpetuals, not only crypto. Binance's currently trading contract list includes hundreds of equity/ETF/commodity symbols. At the time of the snapshot, the most liquid individual-stock candidates in the semis/growth set included SNDK and MU. However, a weekend 24-hour volume number is not a reliable proxy for US regular-session liquidity: these contracts trade when their underlying cash market is closed, and Binance uses special index/mark-price handling in off-hours. The live scanner must recheck order-book quality when the signal occurs.

## Candidate pool

| Role | Instruments to keep in the research watchlist | Why |
|---|---|---|
| Primary high-volatility single names | SNDKUSDT, MUUSDT | High observed turnover and tight top-of-book spread in the snapshot; positive 2026 Q3 and Oct 1–16 mean for the frozen 30-minute opening-momentum screen. Both reversed from negative Q2, so still experimental. |
| Stable comparison names | NVDAUSDT, AMDUSDT | Liquid semiconductor comparisons. NVDA's Q3 momentum screen was positive, but the Oct forward check was flat; do not promote on Q3 alone. |
| Broad-market controls | QQQUSDT, SPYUSDT | Use to measure market direction and relative strength, not as assumed alpha. |
| Other conditional candidates | SKHYNIXUSDT, SAMSUNGUSDT, TSLAUSDT, XAUUSDT, BTCUSDT, SOLUSDT | Keep in a secondary pool; require their own same-session liquidity, cost and out-of-sample tests. |

At snapshot, 24-hour quote volume / top-of-book spread was approximately SNDK $528.6m / 0.1 bp, MU $156.9m / 0.1 bp, NVDA $67.1m / 0.5 bp, AMD $31.8m / 0.2 bp, QQQ $80.6m / 0.1 bp, and SPY $35.9m / 0.1 bp. These numbers are a single Sunday snapshot, not stable liquidity estimates and not evidence that an order of any size would fill at the displayed spread. Exclude leveraged or inverse underlying ETFs (for example SOXL, SOXS, TQQQ) from the initial 2–3x watchlist: stacking product leverage onto futures leverage complicates path and gap risk.

## Proposed instrument screener

Run the following gates in order at every signal time; reject the symbol if any mandatory gate fails.

1. **Contract gate:** symbol is currently `TRADIFI_PERPETUAL` and `TRADING` in the public contract metadata; reject pre-market-only or halted contracts and unsupported user regions. Refresh contract filters, leverage tiers, tick size and funding interval daily and before the first order.
2. **Session gate:** equity and ETF entries only during US regular hours, after the opening five-minute bar has closed, and no new entry after 14:30 ET. Do not carry stock-perp positions into the overnight/weekly closed period in the initial system. Commodity and crypto candidates need separately defined sessions.
3. **Liquidity gate:** at signal time, top-of-book spread ≤ 3 bp; displayed depth within 10 bp on the intended side ≥ 20 times planned notional; estimated round-trip spread, fees and slippage ≤ 15% of the initial stop risk. Require the signal-period quote volume to be ≥ 1.5 times the rolling median for that same 5-minute clock slot over the previous 20 US sessions. If these cannot be measured reliably, reject instead of substituting all-day volume.
4. **Tradability gate:** reject if 5-minute bars are missing, contract/index divergence breaches the configured limit, mark/last price is unstable, funding interval/rate is unknown, or the symbol has a same-day earnings/corporate action without an explicit event policy.
5. **Correlation gate:** only one open position across the semiconductor cluster at a time. If several semis trigger together, rank by spread/depth, relative volume, then relative strength; do not count correlated signals as independent risk.

The numeric limits above are conservative initial *research thresholds*, not claims optimized from past outcomes. Freeze them before a test, then validate threshold robustness without selecting the best point from a dense grid.

## First strategy hypothesis to test

**RTH opening-range continuation with sector confirmation** (entry rule only; needs a proper fill simulator before any performance claim):

- Build the opening range from 09:30–09:45 ET. Use only completed candles.
- After 09:45 ET, consider a long only after a completed 5-minute close above the opening-range high and VWAP, with positive 30-minute relative strength versus QQQ and the semiconductor basket; short is the exact mirror.
- Require the breakout bar's clock-time relative volume ≥ 1.5 and reject if price is already more than 1.5 ATR(5m) from VWAP. Enter no earlier than the next 5-minute open.
- Initial stop: beyond the breakout structure or 1.25 ATR(5m), whichever is farther, subject to a maximum stop distance fixed before testing. Size the order from account risk, not from “3x leverage.”
- Exit experiments to compare, each frozen separately: (A) fixed 2R target; (B) take one-third at 1.5R and trail the rest by 2.5 ATR from the best close; (C) no fixed target, trail the whole position by 2.5 ATR. Close by 15:50 ET. Same-bar stop/target ambiguity resolves to the stop.
- No averaging down. No signal means no trade. Keep order count low; a “daily opportunity” is not a quota.

The hypothesis aims to capture persistent one-way sessions while allowing winners room to run. It is not yet tested; BIN002/BIN003 test a different, simpler 30-minute momentum rule.

## Risk sizing for a small account

Use isolated margin for the first paper/live-simulation design. Set maximum planned loss per trade at 0.25% of equity initially; stress-test 0.50% as a separate variant. Let `R` be the account-risk fraction, `d` the stop distance as a fraction of entry price, and `c` the round-trip cost fraction of notional:

```text
notional / equity = R / (d + c)
initial margin      = notional / chosen leverage
```

For example, if the stop is 1.2% away and costs are provisionally 0.1% of notional, risking 0.25% of equity gives about 0.192× equity notional; at 3x that uses about 0.064× equity as initial margin. The precise cost must use the account's current fee tier, actual funding interval and measured slippage. A 3x setting is a maximum exposure multiplier, not a requirement to use all available buying power. A hard daily stop after two full-risk losses and a total open-risk cap of 0.5% are proposed for initial evaluation, not yet backtested.

## What the existing screen says

The frozen 30-minute direction / 3-hour hold screen was positive for SNDK in Q3 (+1.275% gross per trade, n=64; day-block bootstrap interval +0.571% to +2.008%) and MU in Q3 (+0.338%, n=64; interval crosses zero). Both had negative Q2 results (SNDK −0.522%, MU −0.841%). The Oct 1–16 check returned SNDK +0.770% (n=12), MU +0.670% (n=12), and NVDA −0.060% (n=12), before all costs. This is a small, post-screen sample: SNDK and MU are the first research candidates, not verified edges. The Oct dates were only forward for the three names previously selected; the wider universe was already explored during this design, so those dates cannot now be treated as untouched validation for any newly chosen rule.

## Automation boundary and promotion gates

Build the scanner first as a **candidate alert / paper log**, not an execution bot. It should record timestamp, contract metadata, session, bid/ask/depth, relative volume, QQQ/sector state, signal inputs, proposed entry/stop/exit, estimated costs, rejection reason, and later mark-to-market outcome. Do not create order keys or place orders during this research phase.

Before any execution automation is considered, require a chronologically frozen test with costs and funding, at least 100 trades across at least three market regimes, positive net expectancy in each of the last two truly untouched blocks, a day-cluster bootstrap lower bound above zero, drawdown and loss-streak limits, and a paper-trading period with reconciled fills. These are proposed strict research gates; they do not promise future returns.

## Current product considerations

- Binance's official TradFi Perps FAQ documents special index and mark-price handling when the underlying market is closed. Do not assume an equity perp candle outside US regular hours represents a contemporaneous stock-market move.
- Contract settings can differ and may change. The generic product article's leverage/funding descriptions must not replace the symbol-specific current contract page, exchange metadata and funding feed.
- A February–March 2026 fee promotion is expired; do not reuse its discounted fee rate. Query the current account fee tier and instrument-specific schedule when building the simulator.

## Official references

- [TradFi Perpetuals price/index handling FAQ, updated 2026-09-24](https://www.binance.com/en-KZ/support/faq/detail/fe7dcdf24f1943d98b368f5f9f744398)
- [TradFi instruments listed on Binance Futures](https://www.binance.com/en/academy/articles/tradfi-assets-you-can-trade-on-binance-futures)
- [Binance USDⓈ-M Futures REST API market data documentation](https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data)
- [Binance Futures fees and calculations](https://www.binance.com/en-NG/support/faq/detail/360033544231)
- [NYSE official trading hours and calendar](https://www.nyse.com/trade/hours-calendars)
