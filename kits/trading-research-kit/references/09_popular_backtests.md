# 9. 114 popular support/resistance levels and indicators — backtested

The "Wall Street" levels and indicators you see on YouTube, social media and trading books, turned into **114 hypotheses** and run under identical conditions. Result: **0 beat the baseline rule actually in use; most had a negative mean per trade.**

## Conditions
- Instrument: one 3× leveraged semiconductor ETF, regular-hours intraday — 5-minute signals, 1-minute fills.
- Periods: one research year (full) + the prior year (reference).
- Numbers fixed before seeing results. Entry at the open of the bar after the signal. Stop and target in the same bar → stop. Costs included.
- Unit R = one stop-loss. **≤ +0.10R is noise; negative means costs ate it.**
- Limits: one ticker, two years. Other tickers or timeframes (daily swing trading) may differ. Check yourself with `strategy_audit.py`.

## Support / resistance (level × reaction) — mean R (trades) / prior year
| Level | Reaction | Research year | Prior year |
|---|---|---|---|
| 15-minute opening range (ORB) | Breakout follow | −0.06R (204) | −0.10R |
| 60-minute initial balance (IB) | Breakout follow | +0.02R (132) | −0.07R |
| Prior day high/low | Breakout then pullback | **+0.15R (118)** | −0.16R |
| Camarilla H3/L3 | Fade the false break (61% win rate) | −0.15R (111) | −0.11R |
| Camarilla H4/L4 | Breakout follow | −0.10R (130) | +0.07R |
| High / low of day (HOD/LOD) | Breakout follow | −0.20R (248) | −0.19R |
| Fibonacci 61.8% | First-touch bounce (53–57% win rate) | −0.05R (286) | −0.03R |
| Round numbers | First-touch bounce | −0.28R (81) | −0.16R |
| Prior-day value area VAH/VAL | First-touch bounce | −0.12R (63) | −0.10R |
| VWAP ±2σ | Mean reversion | −0.06R (253) | −0.28R |
| Anchored VWAP | First-touch bounce | −0.05R (196) | −0.39R |
| Prior day + premarket high/low | Fade the false break | −0.07R (235) | −0.25R |
| Double bottom / top (±0.3%) | First-touch bounce | −0.04R (287) | −0.20R |
| Daily SMA 20 / 50 | First-touch bounce | −0.01R (43) | −0.01R |
| 5-minute EMA 200 | First-touch bounce | −0.16R (122) | −0.40R |
| Prior-day pivot R1/S1 | Breakout follow | −0.10R (52) | +0.08R |
| 20-bar channel (Donchian) | Breakout follow | −0.02R (363) | −0.06R |

## Indicators — trades · mean R (research year) / prior year
| Indicator | Research year | Prior year |
|---|---|---|
| EMA 9/20 cross + VWAP | 248 · −0.10R | −0.08R |
| MACD (5-min + 15-min) + VWAP | 205 · −0.12R | −0.02R |
| Supertrend (10,3) + ADX > 25 | 44 · −0.01R | −0.11R |
| RSI(2) mean reversion | 469 · −0.10R (55% win rate) | −0.04R |
| Bollinger (20,2) re-entry | 333 · −0.15R | −0.25R |
| Stochastic (14,3,3) | 477 · −0.20R | −0.28R |
| CCI(20) ±100 | 488 · −0.18R | −0.17R |
| Williams %R(14) | 488 · −0.22R | −0.23R |
| MFI(14) 20/80 | 243 · −0.22R | −0.21R |
| Heikin-Ashi | 299 · −0.20R | −0.17R |
| Parabolic SAR + 15-min EMA | 356 · −0.12R | −0.12R |
| TTM Squeeze | 115 · −0.09R | −0.08R |
| RSI divergence | 97 · −0.06R | −0.11R |
| Aroon(25) | 408 · −0.04R | −0.20R |
| Hull MA(21) + VWAP | 438 · −0.21R | −0.09R |
| EMA ribbon 5·8·13·21 | 386 · −0.06R | −0.25R |
| TD Sequential setup 9 | 234 · −0.21R | −0.41R |
| Three white soldiers / black crows | 72 · +0.04R | −0.17R |

## How to read this
1. **High win rates still lose**: Camarilla H3/L3 won 61% of the time yet averaged −0.15R — targets were close, so wins were small and losses were full stops.
2. **Intraday breakout-following was almost always negative.** Longer opening ranges (15 → 60 min) helped slightly, but stayed near zero.
3. **Almost nothing was positive in both years.** Even the prior-day high/low pullback (+0.15R) was −0.16R the year before.
4. This does not mean indicators are "useless." It means **used alone, for intraday trading, after costs**, they showed no edge here. As filters, for exits, or on other timeframes — test it yourself.
5. Picking the #1 from this table is an illusion (out of 114, some will be positive by luck). If you want to use one, fix its numbers and re-judge on a **different period**.
