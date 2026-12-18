"""Daily portfolio statistics. Returns are fractions, not percentages."""

from dataclasses import dataclass
from decimal import Decimal
from itertools import pairwise
from math import sqrt
from statistics import fmean, stdev

from ..brokers.paper import STARTING_CASH
from .replay import Replay


@dataclass(frozen=True)
class Performance:
    total_return: float
    buy_hold: float
    max_drawdown: float
    sharpe: float | None
    fees: Decimal


def summarize(run: Replay) -> Performance:
    changes = [float(b / a - 1) for a, b in pairwise(run.equity)]
    volatility = stdev(changes) if len(changes) > 1 else 0
    peak = STARTING_CASH
    worst = Decimal(0)
    for value in run.equity:
        peak = max(peak, value)
        worst = min(worst, value / peak - 1)
    return Performance(
        float(run.equity[-1] / STARTING_CASH - 1),
        float(run.bars[-1].close / run.bars[0].close - 1),
        float(worst),
        sqrt(252) * fmean(changes) / volatility if volatility else None,
        sum((fill.fee for fill in run.account.fills), Decimal(0)),
    )
