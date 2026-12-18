"""Trailing indicators on chronological observations."""

from itertools import pairwise
from statistics import fmean


def ema(values, period):
    level = values[0]
    for value in values[1:]:
        level += (value - level) * 2 / (period + 1)
    return level


def macd(closes):
    # At least 34 closes give nine values for the signal EMA.
    line = [
        ema(closes[:end], 12) - ema(closes[:end], 26)
        for end in range(26, len(closes) + 1)
    ]
    return line[-1], ema(line, 9)


def rsi(closes, period=14):
    window = closes[-period - 1 :]
    moves = [b - a for a, b in pairwise(window)]
    total = sum(map(abs, moves))
    return 100 * sum(max(0, x) for x in moves) / total if total else 50


def stochastic(bars):
    low = min(b.low for b in bars)
    high = max(b.high for b in bars)
    return float(100 * (bars[-1].close - low) / (high - low)) if high > low else 50


def directional_index(bars):
    # True range cancels in the ratio of positive to negative movement.
    up = down = 0
    for prev, curr in pairwise(bars):
        rise, fall = curr.high - prev.high, prev.low - curr.low
        if rise > max(fall, 0):
            up += rise
        if fall > max(rise, 0):
            down += fall
    return float(100 * abs(up - down) / (up + down)) if up + down else 0


def adx(bars, period=14):
    """Simple average of the last period DX values."""
    return fmean(
        directional_index(bars[end - period - 1 : end])
        for end in range(len(bars) - period + 1, len(bars) + 1)
    )
