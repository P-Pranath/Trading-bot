"""In-memory long-only fills. No network or credentials."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ..market_data.history import Bar
from ..risk.limits import ALLOCATION

STARTING_CASH = Decimal("100000")


@dataclass(frozen=True)
class Costs:
    fee_bps: int = 0
    slippage_bps: int = 0

    def __post_init__(self):
        for rate in (self.fee_bps, self.slippage_bps):
            if type(rate) is not int or not 0 <= rate <= 1000:
                raise ValueError("costs must be whole basis points from 0 to 1000")


@dataclass(frozen=True)
class Fill:
    date: date
    symbol: str
    side: str
    quantity: int
    price: Decimal
    reason: str
    fee: Decimal


@dataclass
class PaperBroker:
    cash: Decimal = STARTING_CASH
    costs: Costs = Costs()
    shares: int = 0
    entry: Decimal = Decimal(0)
    fills: list[Fill] = field(default_factory=list)

    def fill_open(self, bar: Bar, side: str, reason: str):
        slip = Decimal(self.costs.slippage_bps) / 10000
        rate = Decimal(self.costs.fee_bps) / 10000
        price = bar.open * (1 + slip if side == "BUY" else 1 - slip)
        if side == "BUY" and not self.shares:
            quantity = int(self.cash * ALLOCATION // (price * (1 + rate)))
            if not quantity:
                return
            self.entry = price
            self.shares = quantity
            self.cash -= quantity * price
        elif side == "SELL" and self.shares:
            quantity = self.shares
            self.cash += quantity * price
            self.shares = 0
            self.entry = Decimal(0)
        else:
            return
        fee = quantity * price * rate
        self.cash -= fee
        self.fills.append(
            Fill(bar.date, bar.symbol, side, quantity, price, reason, fee)
        )
