"""Offline replay by default. The optional quote command is read-only."""

import argparse
from pathlib import Path

from .brokers.paper import Costs
from .execution.performance import summarize
from .execution.replay import replay
from .market_data.history import SAMPLE
from .market_data.validation import DataUnavailable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--csv", type=Path, default=SAMPLE, help="daily OHLCV history")
    source.add_argument(
        "--quote", metavar="SYMBOL", help="read a fresh NSE quote via Kite"
    )
    parser.add_argument("--fee-bps", type=int, default=0, help="commission per fill")
    parser.add_argument(
        "--slippage-bps", type=int, default=0, help="adverse price adjustment per fill"
    )
    args = parser.parse_args()
    try:
        costs = Costs(args.fee_bps, args.slippage_bps)
    except ValueError as error:
        parser.error(str(error))
    try:
        if args.quote is not None:
            from .brokers.zerodha import connect

            print(f"NSE:{args.quote} {connect().quote(args.quote)} (read only)")
            return
        run = replay(args.csv, costs=costs)
    except DataUnavailable as exc:
        parser.exit(1, f"Stopped - {exc}\n")
    print(f"SIMULATION | {run.bars[0].symbol} | {len(run.bars)} sessions")
    for fill in run.account.fills:
        print(f"{fill.date} {fill.side} {fill.quantity} @ {fill.price} ({fill.reason})")
    print(
        f"Cash {run.account.cash:.2f} | Shares {run.account.shares} | Equity {run.equity[-1]:.2f}"
    )
    stats = summarize(run)
    ratio = "n/a" if stats.sharpe is None else f"{stats.sharpe:.2f}"
    print(
        f"Return {stats.total_return:.2%} | Buy and hold {stats.buy_hold:.2%} | "
        f"Max drawdown {stats.max_drawdown:.2%} | Sharpe {ratio} | Fees {stats.fees:.2f}"
    )


if __name__ == "__main__":
    main()
