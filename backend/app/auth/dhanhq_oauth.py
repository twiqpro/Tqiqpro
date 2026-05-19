from __future__ import annotations

import logging
from typing import Any, Optional
from urllib.parse import urlencode

import httpx

from app.auth.token_store import StoredToken, TokenStore
from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class DhanHQAuthError(Exception):
    """Raised when DhanHQ OAuth or token operations fail."""


class DhanHQOAuth:
    """
    DhanHQ API key + secret OAuth flow.

    Docs: https://dhanhq.co/docs/v2/authentication/#api-key-secret
    """

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self.store = TokenStore(self.settings.dhanhq_token_file)

    def _headers(self) -> dict[str, str]:
        return {
            "app_id": self.settings.dhanhq_app_id,
            "app_secret": self.settings.dhanhq_app_secret,
            "Accept": "application/json",
        }

    async def generate_consent(self) -> str:
        """Step 1: create consentAppId for browser login."""
        if not self.settings.dhanhq_credentials_configured:
            raise DhanHQAuthError(
                "Set DHANHQ_APP_ID, DHANHQ_APP_SECRET, and DHANHQ_CLIENT_ID in .env"
            )

        url = (
            f"{self.settings.dhanhq_auth_url}/app/generate-consent"
            f"?{urlencode({'client_id': self.settings.dhanhq_client_id})}"
        )

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=self._headers())

        if response.status_code >= 400:
            raise DhanHQAuthError(
                f"generate-consent failed ({response.status_code}): {response.text[:300]}"
            )

        data = response.json()
        consent_app_id = data.get("consentAppId")
        if not consent_app_id:
            raise DhanHQAuthError(f"Missing consentAppId in response: {data}")

        return consent_app_id

    def login_url(self, consent_app_id: str) -> str:
        """Step 2: URL to open in browser for Dhan login."""
        return (
            f"{self.settings.dhanhq_auth_url}/login/consentApp-login"
            f"?{urlencode({'consentAppId': consent_app_id})}"
        )

    async def consume_consent(self, token_id: str) -> StoredToken:
        """Step 3: exchange tokenId for access token (~24h)."""
        url = (
            f"{self.settings.dhanhq_auth_url}/app/consumeApp-consent"
            f"?{urlencode({'tokenId': token_id})}"
        )

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=self._headers())

        if response.status_code >= 400:
            raise DhanHQAuthError(
                f"consumeApp-consent failed ({response.status_code}): {response.text[:300]}"
            )

        data = response.json()
        access_token = data.get("accessToken")
        if not access_token:
            raise DhanHQAuthError(f"Missing accessToken in response: {data}")

        token = StoredToken(
            access_token=access_token,
            expiry_time=str(data.get("expiryTime", "")),
            dhan_client_id=str(data.get("dhanClientId", self.settings.dhanhq_client_id)),
            dhan_client_name=str(data.get("dhanClientName", "")),
        )
        self.store.save(token)
        logger.info("DhanHQ access token stored for client %s", token.dhan_client_id)
        return token

    def get_stored_token(self) -> Optional[StoredToken]:
        return self.store.load()

    def auth_headers(self) -> dict[str, str]:
        """Headers for DhanHQ REST/WebSocket calls."""
        token = self.store.load()
        if not token:
            raise DhanHQAuthError(
                "Not authenticated. Open http://localhost:8000/api/auth/dhan/login "
                "to complete API key login."
            )
        return {
            "access-token": token.access_token,
            "client-id": token.dhan_client_id,
            "Accept": "application/json",
        }

    async def profile(self) -> dict[str, Any]:
        """Verify token via GET /profile."""
        headers = self.auth_headers()
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.settings.dhanhq_base_url}/profile",
                headers=headers,
            )
        if response.status_code >= 400:
            raise DhanHQAuthError(
                f"profile check failed ({response.status_code}): {response.text[:300]}"
            )
        return response.json()
