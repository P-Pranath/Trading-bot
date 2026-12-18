"""Optional Kite integration. Never imported by replay or the dashboard."""

import os
from decimal import Decimal

from ..market_data.quotes import fresh_price
from ..market_data.validation import DataUnavailable
from ..risk.limits import check_order_value
from .kite_http import KiteHTTP


def connect():
    key = os.getenv("KITE_API_KEY")
    token = os.getenv("KITE_ACCESS_TOKEN")
    if not key or not token:
        raise DataUnavailable("set KITE_API_KEY and KITE_ACCESS_TOKEN")
    return ZerodhaBroker(KiteHTTP(key, token))


class ZerodhaBroker:
    def __init__(self, client):
        self._client = client

    def quote(self, symbol: str) -> Decimal:
        return fresh_price(self._client, symbol)

    def submit_limit(
        self, symbol: str, side: str, quantity: int, *, confirm_live: bool = False
    ) -> str:
        """One explicit real submission. Never retry an ambiguous response."""
        if confirm_live is not True:
            raise PermissionError("real order requires explicit confirmation")
        if side not in ("BUY", "SELL") or type(quantity) is not int or quantity <= 0:
            raise ValueError("invalid order")
        # Callers cannot supply a cached price, historical bar or fallback.
        limit = fresh_price(self._client, symbol)
        check_order_value(quantity, limit)
        return self._client.place_order(
            variety="regular",
            exchange="NSE",
            tradingsymbol=symbol,
            transaction_type=side,
            quantity=quantity,
            product="CNC",
            order_type="LIMIT",
            price=float(limit),
            validity="DAY",
        )
