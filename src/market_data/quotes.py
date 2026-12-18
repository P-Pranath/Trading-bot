"""Validate both exchange time and last trade time after the request."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from .validation import DataUnavailable, check_symbol, price

IST = timezone(timedelta(hours=5, minutes=30))
MAX_AGE = timedelta(seconds=10)


def exchange_now():
    return datetime.now(IST)


def _timestamp(value):
    if not isinstance(value, datetime):
        raise DataUnavailable("missing exchange or trade time")
    # Offset-free exchange times are local to the exchange.
    return value.replace(tzinfo=IST) if value.tzinfo is None else value.astimezone(IST)


def fresh_price(client, symbol: str) -> Decimal:
    check_symbol(symbol)
    key = f"NSE:{symbol}"
    try:
        quote = client.quote(key)[key]
        traded = _timestamp(quote["last_trade_time"])
        received = _timestamp(quote["timestamp"])
        if type(quote["last_price"]) not in (int, float, Decimal):
            raise DataUnavailable("non-numeric quote")
        last = price(quote["last_price"])
    except DataUnavailable:
        raise
    except Exception as exc:
        raise DataUnavailable(f"quote unavailable for {key}") from exc
    now = exchange_now()
    if not now - MAX_AGE <= traded <= received <= now:
        raise DataUnavailable("stale, future or inconsistent quote")
    return last
