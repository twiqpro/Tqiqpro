"""
Test DhanHQ connectivity using API key + secret OAuth token store.

Prerequisites:
  1. DHANHQ_APP_ID, DHANHQ_APP_SECRET, DHANHQ_CLIENT_ID in .env
  2. Complete login once: http://localhost:8000/api/auth/dhan/login

Run:
    pytest tests/test_dhanhq_connection.py -v -s
"""

import pytest

from app.auth.dhanhq_oauth import DhanHQAuthError, DhanHQOAuth
from app.config import get_settings


def _credentials_configured() -> bool:
    return get_settings().dhanhq_credentials_configured


def _token_stored() -> bool:
    return DhanHQOAuth().get_stored_token() is not None


@pytest.mark.skipif(
    not _credentials_configured(),
    reason="Set DHANHQ_APP_ID, DHANHQ_APP_SECRET, DHANHQ_CLIENT_ID in .env",
)
@pytest.mark.skipif(
    not _token_stored(),
    reason="No stored token — run GET /api/auth/dhan/login in browser first",
)
@pytest.mark.asyncio
async def test_dhanhq_profile_via_oauth_token() -> None:
    """Verify stored OAuth token works against DhanHQ profile API."""
    oauth = DhanHQOAuth()
    profile = await oauth.profile()
    print(f"Profile: {profile}")
    assert profile.get("dhanClientId") or profile.get("tokenValidity")
