from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Union

logger = logging.getLogger(__name__)

# Refresh / re-login window before official expiry
_TOKEN_SKEW = timedelta(minutes=5)


@dataclass
class StoredToken:
    access_token: str
    expiry_time: str
    dhan_client_id: str
    dhan_client_name: str = ""
    updated_at: str = ""

    def is_valid(self) -> bool:
        expiry = _parse_expiry(self.expiry_time)
        if expiry is None:
            return bool(self.access_token)
        return datetime.now(timezone.utc) < (expiry - _TOKEN_SKEW)


def _parse_expiry(value: str) -> Optional[datetime]:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    for fmt in (
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%d/%m/%Y %H:%M",
    ):
        try:
            dt = datetime.strptime(normalized.split("+")[0], fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        logger.warning("Could not parse token expiry: %s", value)
        return None


class TokenStore:
    def __init__(self, path: Union[str, Path]) -> None:
        self.path = Path(path)

    def load(self) -> Optional[StoredToken]:
        if not self.path.exists():
            return None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            token = StoredToken(**data)
            return token if token.is_valid() else None
        except (json.JSONDecodeError, TypeError, KeyError) as exc:
            logger.warning("Invalid token file %s: %s", self.path, exc)
            return None

    def save(self, token: StoredToken) -> None:
        payload = asdict(token)
        if not payload.get("updated_at"):
            payload["updated_at"] = datetime.now(timezone.utc).isoformat()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        try:
            self.path.chmod(0o600)
        except OSError:
            pass

    def clear(self) -> None:
        if self.path.exists():
            self.path.unlink()

    def status(self) -> dict:
        raw = None
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                raw = None

        if not raw:
            return {"authenticated": False, "message": "No token stored. Visit /api/auth/dhan/login"}

        token = StoredToken(**raw)
        return {
            "authenticated": token.is_valid(),
            "dhan_client_id": token.dhan_client_id,
            "dhan_client_name": token.dhan_client_name,
            "expiry_time": token.expiry_time,
            "updated_at": token.updated_at,
            "message": "Token active" if token.is_valid() else "Token expired — login again",
        }
