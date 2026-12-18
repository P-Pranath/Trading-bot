"""Daily trend, volume and reversal rules."""

from statistics import fmean

from ..indicators.technical import adx, ema, macd, rsi, stochastic
from ..market_data.history import Bar

WARMUP = 34
WINDOW = 100


def signal(bars: list[Bar]) -> str:
    if len(bars) < WARMUP:
        return "HOLD"
    closes = [float(bar.close) for bar in bars]
    if (
        fmean(abs(b / a - 1) for a, b in zip(closes[-10:-1], closes[-9:], strict=True))
        > 0.05
    ):
        return "HOLD"
    trend = adx(bars)
    if trend < 25:
        return "HOLD"

    last = closes[-1]
    average = fmean(closes[-20:])
    fast, slow = ema(closes, 12), ema(closes, 26)
    line, reference = macd(closes)
    strength, k = rsi(closes), stochastic(bars[-14:])
    volume = bars[-1].volume / fmean(b.volume for b in bars[-20:])
    if trend > 30 and volume > 2:
        if last > max(closes[-5:-1]):
            return "BUY"
        if last < min(closes[-5:-1]):
            return "SELL"
    if strength < 35 and k < 30 and last > average * 0.98:
        return "BUY"
    if strength > 65 and k > 70 and last < average * 1.02:
        return "SELL"
    if volume > 1.5 and fast > slow and last >= closes[-2]:
        return "BUY"
    if volume > 1.5 and fast < slow and last <= closes[-2]:
        return "SELL"
    if volume > 1.3 and line != reference:
        return "BUY" if line > reference else "SELL"
    return "HOLD"
