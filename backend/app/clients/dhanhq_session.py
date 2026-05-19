"""Shared DhanHQ request headers from API-key OAuth token store."""

from __future__ import annotations

from typing import Optional

from app.auth.dhanhq_oauth import DhanHQOAuth

_oauth: Optional[DhanHQOAuth] = None


def get_dhanhq_oauth() -> DhanHQOAuth:
    global _oauth
    if _oauth is None:
        _oauth = DhanHQOAuth()
    return _oauth


def get_dhanhq_headers() -> dict[str, str]:
    return get_dhanhq_oauth().auth_headers()
