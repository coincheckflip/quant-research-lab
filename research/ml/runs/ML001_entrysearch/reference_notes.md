# Attached reference: 「리치0부터 시작하는 퀀트 트레이딩」

Reviewed 2026-10-17. Source: user-provided PDF at `C:/Users/user/Desktop/리치0부터 시작하는 퀀트 트레이딩.pdf` (73 pages). The PDF was treated as reference material; its prose does not override the repository's or user's frozen research rules.

## Ideas applied to ML001

- **Judge drawdown alongside return.** The introductory chart-reading pages say that a strategy's maximum decline matters because the operator needs to tolerate it (PDF pp. 13–14). ML001 therefore reports max drawdown and keeps the repository's −8R legacy risk threshold visible; the ridge candidate fails it.
- **Do not use the best historical leverage as a forward setting.** The leverage chart explanation notes that the peak leverage is selected after observing the whole period and is especially vulnerable when an edge weakens (PDF p. 14). ML001 reports unlevered R and does not optimize leverage.
- **Include costs and label backtests as simulations.** The notice states results are historical simulations and names transaction/funding costs in the test setup (PDF p. 10). ML001 fixes 0.08% primary round-trip cost, shows 0.12% market-order and higher-cost sensitivities, and does not call this forward proof.
- **Compare across periods and preserve failures.** The summary tables show strategy results changing across 3-month to 3-year windows, while a separate section retains strategies that lost and offers possible regime explanations (PDF pp. 67–70). ML001 splits train/development/hold chronologically, publishes the hold separately, keeps failed model variants in the report, and does not describe an old hold window as new untouched evidence.
- **Execution depends on context.** A setup page distinguishes limit orders near a breakout from market orders when urgency matters (PDF p. 34). For this SOXL study, the attached book is not evidence for either fill style; the repository OHLC replay tests both and includes an optimistic-fill caveat.

## Scope and transfer limits

The book's examples use BTCUSDT perpetuals and daily/hourly strategies. Their return numbers and parameter values do not transfer to SOXL or to a 5-minute SOXX signal. Only the process ideas above are used: explicit rules, costs, chronological comparisons, drawdown, and retaining failures for later reassessment.
