#!/usr/bin/env python3
"""cost_calc.py — what one round trip really costs you, and what it takes to beat it.

Example:
    python cost_calc.py --taker 0.05 --maker 0.02 --spread 0.04 --slip 0.03 \
        --avg-win 1.5 --avg-loss 1.0 --gross-edge 0.12

All inputs are % of price. For "commission-free" stocks set --taker 0 and put the bid-ask spread in --spread.
For a per-share or per-contract commission, convert it to % of the position first.
Output: round-trip cost, break-even win rate, gross edge ÷ cost ratio, 2x-cost stress test.
"""
import argparse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--taker", type=float, default=0.05, help="market-order fee %% (one side)")
    ap.add_argument("--maker", type=float, default=0.02, help="limit-order fee %% (one side)")
    ap.add_argument("--entry", choices=["taker", "maker"], default="taker")
    ap.add_argument("--exit", choices=["taker", "maker"], default="taker", help="stops are usually market orders")
    ap.add_argument("--rebate", type=float, default=0.0, help="fee rebate fraction 0-1")
    ap.add_argument("--spread", type=float, default=0.0, help="bid-ask spread %% (paid once per round trip)")
    ap.add_argument("--slip", type=float, default=0.0, help="slippage %% per market order")
    ap.add_argument("--funding", type=float, default=0.0, help="funding / overnight financing %% per event")
    ap.add_argument("--funding-hits", type=float, default=0.0, help="avg funding events crossed while holding")
    ap.add_argument("--fx", type=float, default=0.0, help="currency conversion / transfer costs spread per trade, %%")
    ap.add_argument("--avg-win", type=float, help="average win %% (before costs)")
    ap.add_argument("--avg-loss", type=float, help="average loss %% (before costs, positive number)")
    ap.add_argument("--gross-edge", type=float, help="mean return per trade before costs, %%")
    a = ap.parse_args()

    fee = {"taker": a.taker, "maker": a.maker}
    fees = (fee[a.entry] + fee[a.exit]) * (1 - a.rebate)
    slip = a.slip * ((a.entry == "taker") + (a.exit == "taker"))
    rt = fees + a.spread + slip + a.funding * a.funding_hits + a.fx
    print("# Round-trip cost breakdown (% of price)\n")
    print("| Item | % |\n|---|---|")
    for k, v in [("Fees (after rebate)", fees), ("Spread", a.spread), ("Slippage", slip),
                 ("Funding / financing", a.funding * a.funding_hits), ("FX / transfers", a.fx), ("**Round trip total**", rt)]:
        print(f"| {k} | {v:.3f} |")
    print(f"\nLeverage multiplies cost on the account too: at 3x you pay {rt*3:.2f}% of the account per trade.")
    if a.avg_win and a.avg_loss:
        w, l = a.avg_win - rt, a.avg_loss + rt
        be = l / (w + l)
        print(f"\nBreak-even win rate: win {a.avg_win}% / loss {a.avg_loss}% -> {a.avg_loss/(a.avg_win+a.avg_loss):.1%} before costs, **{be:.1%}** after costs")
    if a.gross_edge is not None:
        ratio = a.gross_edge / rt if rt else float("inf")
        print(f"\nGross edge {a.gross_edge:+.3f}% ÷ cost {rt:.3f}% = **{ratio:.2f}x**")
        print(f"- Net per trade: {a.gross_edge - rt:+.3f}% · at 2x cost: {a.gross_edge - 2*rt:+.3f}%")
        verdict = ("eaten by costs (< 1x)" if ratio < 1 else "thin — slightly worse fills take it to zero (1-2x)" if ratio < 2
                   else "survivable (2x or more)")
        print(f"- Verdict: {verdict}")
    print("\nCheck: real spreads and slippage change with time of day and liquidity. Measure them with small live orders, then re-enter.")


if __name__ == "__main__":
    main()
