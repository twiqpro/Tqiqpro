from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_auth_status_shape() -> None:
    response = client.get("/api/auth/dhan/status")
    assert response.status_code == 200
    data = response.json()
    assert "authenticated" in data
    assert isinstance(data["authenticated"], bool)
    assert "message" in data


def test_login_url_requires_credentials(monkeypatch) -> None:
    from app.config import get_settings

    get_settings.cache_clear()

    monkeypatch.setenv("DHANHQ_APP_ID", "")
    monkeypatch.setenv("DHANHQ_APP_SECRET", "")
    monkeypatch.setenv("DHANHQ_CLIENT_ID", "")
    get_settings.cache_clear()

    response = client.get("/api/auth/dhan/login-url")
    assert response.status_code == 400
    get_settings.cache_clear()
