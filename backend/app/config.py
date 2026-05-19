from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[1]
_REPO_ROOT = _BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(
            _BACKEND_DIR / ".env",
            _REPO_ROOT / ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Market Structure Chart Engine"
    environment: str = "development"
    debug: bool = True

    # DhanHQ API key + secret (OAuth) — https://dhanhq.co/docs/v2/authentication/#api-key-secret
    dhanhq_app_id: str = ""
    dhanhq_app_secret: str = ""
    dhanhq_client_id: str = ""
    dhanhq_redirect_url: str = "http://localhost:8000/api/auth/dhan/callback"
    dhanhq_base_url: str = "https://api.dhan.co/v2"
    dhanhq_auth_url: str = "https://auth.dhan.co"

    # Cached access token file (written after OAuth login)
    dhanhq_token_file: str = str(_BACKEND_DIR / ".dhan_token.json")

    # Nifty 50 index — Dhan SECURITY_ID 13 (NSE, segment I)
    nifty_security_id: str = "13"
    nifty_exchange_segment: str = "IDX_I"
    nifty_default_interval: str = "5M"
    nifty_feed_url: str = "wss://api-feed.dhan.co"

    redis_url: str = "redis://localhost:6379/0"

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def dhanhq_credentials_configured(self) -> bool:
        return bool(
            self.dhanhq_app_id
            and self.dhanhq_app_secret
            and self.dhanhq_client_id
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
