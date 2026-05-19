from __future__ import annotations

from typing import Any, Optional


def build_oi_profile(
    option_chain: dict[str, Any],
    *,
    spot: Optional[float] = None,
    step: float = 50.0,
    range_strikes: int = 8,
) -> dict[str, Any]:
    """
    Build strike-wise call/put OI profile and key S/R from Dhan option chain `oc` map.
    """
    oc = option_chain.get("oc") or {}
    if spot is None:
        spot = float(option_chain.get("last_price") or 0)

    rows: list[dict[str, Any]] = []
    for strike_str, legs in oc.items():
        try:
            strike = float(strike_str)
        except (TypeError, ValueError):
            continue
        ce = legs.get("ce") or {}
        pe = legs.get("pe") or {}
        call_oi = int(ce.get("oi") or 0)
        put_oi = int(pe.get("oi") or 0)
        if call_oi <= 0 and put_oi <= 0:
            continue
        rows.append(
            {
                "strike": strike,
                "call_oi": call_oi,
                "put_oi": put_oi,
                "total_oi": call_oi + put_oi,
            }
        )

    if not rows or spot <= 0:
        return {
            "spot": spot,
            "step": step,
            "strikes": [],
            "resistance": None,
            "support": None,
        }

    center = round(spot / step) * step
    lo = center - range_strikes * step
    hi = center + range_strikes * step
    filtered = [r for r in rows if lo <= r["strike"] <= hi]
    filtered.sort(key=lambda r: r["strike"])

    above = [r for r in filtered if r["strike"] > spot]
    below = [r for r in filtered if r["strike"] < spot]

    resistance_row = max(above, key=lambda r: r["total_oi"], default=None) if above else None
    support_row = max(below, key=lambda r: r["total_oi"], default=None) if below else None

    def _level(row: Optional[dict[str, Any]], label: str) -> Optional[dict[str, Any]]:
        if not row:
            return None
        return {
            "level": row["strike"],
            "type": label,
            "call_oi": row["call_oi"],
            "put_oi": row["put_oi"],
            "total_oi": row["total_oi"],
        }

    return {
        "spot": spot,
        "step": step,
        "strikes": filtered,
        "resistance": _level(resistance_row, "resistance"),
        "support": _level(support_row, "support"),
    }
