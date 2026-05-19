from app.clients.dhanhq_client import DhanHQClient


def test_parse_ohlc_response() -> None:
    data = {
        "open": [100.0, 101.0],
        "high": [105.0, 106.0],
        "low": [99.0, 100.0],
        "close": [104.0, 105.0],
        "volume": [1000, 1100],
        "timestamp": [1700000000, 1700003600],
        "open_interest": [0, 500],
    }
    candles = DhanHQClient.parse_ohlc_response(data)
    assert len(candles) == 2
    assert candles[0].open == 100.0
    assert candles[1].volume == 1100
    assert candles[1].open_interest == 500


def test_parse_empty_ohlc() -> None:
    assert DhanHQClient.parse_ohlc_response({}) == []
