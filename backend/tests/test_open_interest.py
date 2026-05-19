from app.indicators.open_interest import calculate_oi_levels


def test_oi_levels_support_resistance() -> None:
    candles = [
        {"close": 24500, "open_interest": 1000},
        {"close": 24550, "open_interest": 5000},
        {"close": 24600, "open_interest": 2000},
        {"close": 24450, "open_interest": 8000},
    ]
    levels = calculate_oi_levels(candles, current_price=24520, step=50)
    assert len(levels) >= 1
    types = {lv["type"] for lv in levels}
    assert "support" in types or "resistance" in types
