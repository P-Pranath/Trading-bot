from decimal import Decimal

ALLOCATION = Decimal("0.15")
MAX_ORDER_INR = Decimal("10000")


def check_order_value(quantity: int, limit: Decimal):
    if quantity > MAX_ORDER_INR / limit:
        raise ValueError("order exceeds the INR 10,000 limit")


def exit_reason(close, entry, peak):
    if close <= entry * Decimal("0.95"):
        return "stop loss"
    if close <= peak * Decimal("0.97"):
        return "trailing stop"
    if close >= entry * Decimal("1.10"):
        return "profit target"
    return None
