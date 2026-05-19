from app.indicators.candle_aggregator import CandleAggregator


def test_candle_closes_on_new_bucket() -> None:
    agg = CandleAggregator("1M")
    base = 1_700_000_000

    assert agg.add_tick(100.0, 10, base) is None
    assert agg.add_tick(101.0, 5, base + 30) is None

    closed = agg.add_tick(102.0, 3, base + 60)
    assert closed is not None
    assert closed.close == 101.0
    assert closed.volume == 15
