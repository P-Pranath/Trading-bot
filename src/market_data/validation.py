import re
from decimal import Decimal, InvalidOperation


class DataUnavailable(ValueError):
    """Data failed validation or the provider could not be reached."""


def price(value) -> Decimal:
    if isinstance(value, str) and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        raise DataUnavailable("invalid price")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise DataUnavailable("invalid price") from exc
    if not result.is_finite() or not Decimal("0.000001") <= result <= 10**12:
        raise DataUnavailable("price outside supported range")
    return result


def check_symbol(symbol: str):
    if not isinstance(symbol, str) or not re.fullmatch(
        r"[A-Z0-9][A-Z0-9&.-]{0,29}", symbol
    ):
        raise DataUnavailable("invalid symbol")
