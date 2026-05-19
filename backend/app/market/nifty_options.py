from __future__ import annotations

from datetime import date
from typing import Optional

from app.clients.dhanhq_client import DhanHQClient
from app.config import get_settings
from app.market.nifty import get_nifty_instrument

_settings = get_settings()
_dhan = DhanHQClient()


async def get_nearest_nifty_expiry() -> Optional[str]:
    """Nearest future expiry for Nifty index options."""
    inst = await get_nifty_instrument()
    scrip = int(_settings.nifty_security_id or inst.security_id)
    expiries = await _dhan.get_option_chain_expiry_list(scrip, inst.exchange_segment)
    if not expiries:
        return None

    today = date.today()

    def parse_exp(s: str) -> date:
        return date.fromisoformat(s[:10])

    future = [e for e in expiries if parse_exp(e) >= today]
    pool = sorted(future or expiries, key=parse_exp)
    return pool[0] if pool else None


async def fetch_nifty_option_chain(expiry: Optional[str] = None) -> dict:
    inst = await get_nifty_instrument()
    scrip = int(_settings.nifty_security_id or inst.security_id)
    exp = expiry or await get_nearest_nifty_expiry()
    if not exp:
        return {}
    return await _dhan.get_option_chain(scrip, inst.exchange_segment, exp)
