from datetime import datetime

from app.indicators.candle_aggregator import CandleAggregator, IST


def test_5m_bucket_uses_ist() -> None:
    # 2026-05-18 09:17 IST → bucket 09:15
    ts = int(datetime(2026, 5, 18, 9, 17, 0, tzinfo=IST).timestamp())
    bucket = CandleAggregator.candle_start_ts(ts, "5M")
    expected = int(datetime(2026, 5, 18, 9, 15, 0, tzinfo=IST).timestamp())
    assert bucket == expected
