from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from ..brokers.paper import Costs, PaperBroker
from ..market_data.history import SAMPLE, Bar, read_history
from ..market_data.validation import DataUnavailable
from ..risk.limits import exit_reason
from ..strategies.momentum import WARMUP, WINDOW, signal


@dataclass
class Replay:
    bars: list[Bar]
    account: PaperBroker
    equity: list[Decimal]


def replay(path: Path = SAMPLE, *, costs: Costs | None = None) -> Replay:
    bars = read_history(path)
    if len(bars) < WARMUP:
        raise DataUnavailable(f"need at least {WARMUP} daily bars")
    account = PaperBroker(costs=costs or Costs())
    equity = []
    pending = None
    peak = Decimal(0)
    for index, bar in enumerate(bars):
        if pending:
            account.fill_open(bar, *pending)
            pending = None
            peak = account.entry
        equity.append(account.cash + account.shares * bar.close)
        history = bars[max(0, index + 1 - WINDOW) : index + 1]
        if account.shares:
            peak = max(peak, bar.close)
            reason = exit_reason(bar.close, account.entry, peak)
            if reason or signal(history) == "SELL":
                pending = ("SELL", reason or "strategy")
        elif signal(history) == "BUY":
            pending = ("BUY", "strategy")
    return Replay(bars, account, equity)
