from __future__ import annotations

from typing import Optional


def calculate_ema(closes: list[float], period: int) -> list[Optional[float]]:
    """
    Exponential Moving Average aligned to *closes* length.

    First (period - 1) values are None. EMA starts at index period - 1 using SMA seed.
    """
    n = len(closes)
    if period < 1:
        raise ValueError("period must be >= 1")

    result: list[Optional[float]] = [None] * n
    if n < period:
        return result

    sma = sum(closes[:period]) / period
    result[period - 1] = sma
    multiplier = 2 / (period + 1)

    prev = sma
    for i in range(period, n):
        prev = (closes[i] - prev) * multiplier + prev
        result[i] = prev

    return result


def calculate_emas(
    closes: list[float],
    periods: list[int],
) -> dict[str, list[Optional[float]]]:
    """Return ema_{period} keys for each period."""
    return {f"ema_{p}": calculate_ema(closes, p) for p in periods}
