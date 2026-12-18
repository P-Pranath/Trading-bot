"""Strict, single-instrument daily OHLCV input."""

import csv
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from .validation import DataUnavailable, check_symbol, price

SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "msft.csv"


@dataclass(frozen=True)
class Bar:
    date: date
    symbol: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


def read_history(path: Path) -> list[Bar]:
    bars = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = csv.reader(file, strict=True)
            if next(rows, []) != list(Bar.__annotations__):
                raise DataUnavailable("expected date,symbol,open,high,low,close,volume")
            for row in rows:
                try:
                    day, symbol, opening, high, low, close, volume = row
                    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
                        raise DataUnavailable("expected YYYY-MM-DD")
                    if not re.fullmatch(r"[0-9]+", volume):
                        raise DataUnavailable("invalid volume")
                    check_symbol(symbol)
                    bar = Bar(
                        date.fromisoformat(day),
                        symbol,
                        price(opening),
                        price(high),
                        price(low),
                        price(close),
                        int(volume),
                    )
                    if not (
                        bar.low <= bar.open <= bar.high
                        and bar.low <= bar.close <= bar.high
                    ):
                        raise DataUnavailable("inconsistent OHLC")
                    if not 0 < bar.volume <= 10**15:
                        raise DataUnavailable("invalid volume")
                    if bars and (
                        bar.date <= bars[-1].date or symbol != bars[-1].symbol
                    ):
                        raise DataUnavailable(
                            "expected increasing dates for one symbol"
                        )
                except ValueError as exc:
                    raise DataUnavailable(f"line {rows.line_num} - {exc}") from exc
                bars.append(bar)
    except (OSError, UnicodeError, csv.Error) as exc:
        raise DataUnavailable(f"cannot read history - {exc}") from exc
    if not bars:
        raise DataUnavailable("empty history")
    return bars
