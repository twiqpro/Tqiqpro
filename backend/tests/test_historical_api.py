from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.models.market import CandleData

client = TestClient(app)

SAMPLE_CANDLES = [
    CandleData(
        timestamp=1700000000,
        open=100,
        high=105,
        low=99,
        close=104,
        volume=1000,
    )
]


@patch("app.routes.historical.instruments.resolve_security_id", new_callable=AsyncMock)
@patch("app.routes.historical.client.get_historical_data", new_callable=AsyncMock)
@patch("app.routes.historical.cache.get", new_callable=AsyncMock, return_value=None)
@patch("app.routes.historical.cache.set", new_callable=AsyncMock)
def test_historical_endpoint_success(
    mock_set,
    mock_cache_get,
    mock_fetch,
    mock_resolve,
) -> None:
    mock_resolve.return_value = ("1333", "RELIANCE", "NSE_EQ", "EQUITY")
    mock_fetch.return_value = SAMPLE_CANDLES

    response = client.get("/api/historical/RELIANCE?interval=1D&limit=10")

    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "RELIANCE"
    assert data["security_id"] == "1333"
    assert data["count"] == 1
    assert data["candles"][0]["close"] == 104


@patch("app.routes.historical.instruments.resolve_security_id", new_callable=AsyncMock)
def test_historical_not_found(mock_resolve) -> None:
    mock_resolve.side_effect = ValueError("No instrument found for 'INVALID'")

    response = client.get("/api/historical/INVALID")
    assert response.status_code == 404
