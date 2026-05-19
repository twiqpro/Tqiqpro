from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.auth.token_store import StoredToken, TokenStore


def test_token_validity_with_future_expiry(tmp_path: Path) -> None:
    expiry = (datetime.now(timezone.utc) + timedelta(hours=12)).strftime(
        "%Y-%m-%dT%H:%M:%S"
    )
    token = StoredToken(
        access_token="test-token",
        expiry_time=expiry,
        dhan_client_id="123",
    )
    assert token.is_valid() is True


def test_token_store_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "token.json"
    store = TokenStore(path)
    token = StoredToken(
        access_token="abc",
        expiry_time="2099-01-01T00:00:00",
        dhan_client_id="999",
        dhan_client_name="Test User",
    )
    store.save(token)
    loaded = store.load()
    assert loaded is not None
    assert loaded.access_token == "abc"
    assert loaded.dhan_client_id == "999"
