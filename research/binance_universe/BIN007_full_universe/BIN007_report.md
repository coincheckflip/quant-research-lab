# BIN007: broad-universe opening-range strategy screen

## Decision

No strategy or instrument passes a strict evidence gate yet. The best research pair is **SNDKUSDT with the wide trailing exit** and **MUUSDT with the fixed 2R exit**, but neither is ready for live automation. Keep NVDA and QQQ as control instruments. Do not promote COIN, AMD, or the highest October rank based on the short October sample.

The candidates' day-cluster bootstrap intervals all cross zero. The sample sizes are modest (SNDK 16 trades in Q2 and Q3; MU 19 and 21; only 4 and 2 October signals respectively). The test also has a cross-screen selection effect: these names had already stood out in earlier momentum research. The October segment is exploratory because the same dates were already inspected in BIN003/BIN005. No genuinely untouched period is left for this rule.

## Frozen strategy

The same 5-minute strategy was applied across the US equity/ETF pool screened in BIN002, excluding Korean shares because 10:05 ET is not their cash-market session:

- Opening range: 09:30–09:45 ET.
- Starting at 09:45 ET, take the first completed 5-minute close outside the opening range, above VWAP for longs or below VWAP for shorts.
- Require price direction to agree with relative strength versus QQQ, clock-slot volume ≥1.5× the median of the prior 20 US sessions, and distance from VWAP ≤1.5 ATR(14).
- Enter at the next 5-minute open. Initial stop is 1.25 ATR(14); reject stop distance above 1.8% of price. Stop wins same-bar stop/target ambiguity. Close by the 15:55–16:00 ET bar.
- Compare fixed 2R target, one-third at 1.5R with a 2.5 ATR close-based trail, and a whole-position 2.5 ATR close-based trail after +1R.
- Apply actual historical funding settlements when a trade spans a settlement. Show two additional round-trip friction scenarios of 0.10% and 0.20% of notional for fees plus slippage. These are assumptions, not verified account fees or historical fills.

## Shortlist results

Mean net return per trade after historical funding and 0.20% assumed round-trip friction:

| Contract / exit | Q2 n / mean | Q3 n / mean | Oct 1–16 n / mean |
|---|---:|---:|---:|
| SNDK / 2R | 16 / +0.218% | 16 / +0.417% | 4 / −0.064% |
| **SNDK / wide trail** | **16 / +0.286%** | **16 / +0.454%** | **4 / +0.544%** |
| SNDK / partial + trail | 16 / +0.208% | 16 / +0.425% | 4 / +0.304% |
| **MU / 2R** | **19 / +0.204%** | **21 / +0.399%** | 2 / −0.207% |
| MU / wide trail | 19 / +0.542% | 21 / +0.007% | 2 / +0.665% |
| MU / partial + trail | 19 / +0.394% | 21 / +0.045% | 2 / +0.345% |

Although SNDK's wide trail has the best consistency across these slices, its daily-block 95% bootstrap intervals are broad and cross zero: Q2 −0.781% to +1.441%, Q3 −0.593% to +1.865%, October −0.820% to +1.908%. MU's fixed 2R intervals also cross zero: Q2 −0.609% to +1.053%, Q3 −0.295% to +1.110%, October −0.924% to +0.510%. These are nominal intervals and are not adjusted for screening multiple symbols and exit variants. Trade-sum peak-to-trough drawdowns in these small blocks reached −4.73% for SNDK's Q2 wide trail and −3.92% for MU's Q3 fixed-2R path, before conversion to account exposure.

SNDK is therefore the best **instrument to prioritize for further paper testing**, not a proven winner. MU is a useful second candidate, but the exit ranking changes by period. A 50% win rate alongside a positive mean also shows the results rely on occasional larger winners, which makes the exit and execution assumptions important.

## Wider pool

The identical rules and exits were applied to 25 US equity/ETF symbols, with QQQ as relative-strength input and SPY as an additional comparison. Only SNDK and MU had at least 10 trades and positive mean net returns after 0.20% friction in both Q2 and Q3 for either the fixed-target or trailing variants. AMD was nearly flat in Q3 and negative in the October ORB slice; COIN was materially negative in Q3. The top October results for other symbols were based on only 1–6 signals and do not override their earlier periods.

This is a grossly simplified bar-based simulation. The data lack historical bid/ask depth and order fills, so the cost scenarios cannot reproduce market-impact slippage, stop gaps or partial fills. Funding was included from Binance's public settlement history. Contract permissions, symbol-specific specifications and the user's current fee tier still need checking at runtime.

## Screener recommendation

Build an alert-only scanner for SNDK and MU first, with NVDA/QQQ as controls. Keep the conditional wider pool (AMD, COIN, MSTR, TSLA, other semiconductors) inactive until it meets the same predeclared gates. At a signal, reject a symbol if contract status is not `TRADING`, if the US cash session is closed, if 5-minute history is incomplete, if spread/depth fails, if estimated friction is too large relative to stop risk, or if an earnings/corporate-action policy is unresolved. Rank simultaneous semiconductor signals by execution quality and relative strength; cap total exposure across that correlated group.

Use isolated margin and size from planned loss, not the leverage selector: `notional = equity × risk_fraction ÷ (stop_fraction + estimated_cost_fraction)`. For the first paper phase, use 0.25% equity risk per trade and separately stress 0.50%; do not treat 2–3x as a goal. No averaging down, and close equity-perp positions before the underlying market session ends.

The next valid evidence block must be genuinely later than this study. Keep the rule frozen, collect paper signals and realistic fill estimates, and require the lower bound of a daily-cluster confidence interval to turn positive before considering a candidate for execution automation. The current results fail that gate.

## Files

- `BIN007_full_universe_orb.py`: archive and forward-period broad-pool evaluation.
- `BIN007_trades.csv`: individual signal and exit outcomes.
- `BIN007_summary.csv`: per-symbol/per-period/per-exit results.
- `BIN007_robustness_summary.py` and `BIN007_candidate_robustness.csv`: daily-bootstrap intervals, drawdown and loss streaks for the primary candidates.
- `../BIN006_opening_range/BIN006_orb_exit_study.py`: rule, simulator and cost/funding calculations.

## References

- [Binance TradFi Perps index and mark-price FAQ](https://www.binance.com/en-KZ/support/faq/detail/fe7dcdf24f1943d98b368f5f9f744398)
- [Binance USDⓈ-M Futures market-data documentation](https://developers.binance.info/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data)
- [Binance futures fee FAQ](https://www.binance.com/en-NG/support/faq/detail/360033544231)
- [NYSE 2026 hours and holidays](https://www.nyse.com/trade/hours-calendars)
