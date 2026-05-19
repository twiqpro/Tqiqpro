from __future__ import annotations

from typing import Optional


def calculate_oi_levels(
    candles: list[dict],
    *,
    current_price: Optional[float] = None,
    step: float = 50.0,
    top_n: int = 4,
) -> list[dict]:
    """
    Find support/resistance from OI concentration by price bucket.

    Each candle dict should have: close (or level), open_interest (or oi).
    """
    if not candles:
        return []

    buckets: dict[float, float] = {}
    for c in candles:
        oi = c.get("open_interest") or c.get("oi") or 0
        if not oi or oi <= 0:
            continue
        price = float(c.get("close") or c.get("level") or c.get("price") or 0)
        if price <= 0:
            continue
        key = round(price / step) * step
        buckets[key] = buckets.get(key, 0) + float(oi)

    if not buckets:
        return []

    if current_price is None:
        current_price = float(candles[-1].get("close", 0))

    ranked = sorted(buckets.items(), key=lambda x: x[1], reverse=True)[:top_n]
    levels: list[dict] = []
    for level, oi_sum in ranked:
        zone_half = step * 0.5
        levels.append(
            {
                "level": level,
                "type": "support" if level < current_price else "resistance",
                "oi_concentration": int(oi_sum),
                "zone": (level - zone_half, level + zone_half),
            }
        )
    return sorted(levels, key=lambda x: x["level"])
