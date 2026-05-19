from app.indicators.ema import calculate_ema, calculate_emas


def test_ema_length_matches_input() -> None:
    closes = [float(i) for i in range(1, 21)]
    ema = calculate_ema(closes, 5)
    assert len(ema) == len(closes)
    assert ema[3] is None
    assert ema[4] is not None


def test_ema_first_values_none_until_period() -> None:
    closes = [44, 44.34, 44.09, 43.61, 44.33, 44.83, 45.10]
    ema = calculate_ema(closes, 5)
    assert ema[0] is None
    assert ema[4] is not None
    assert ema[5] is not None


def test_calculate_emas_keys() -> None:
    closes = [float(i) for i in range(30)]
    out = calculate_emas(closes, [9, 20])
    assert "ema_9" in out
    assert "ema_20" in out
    assert len(out["ema_9"]) == 30
