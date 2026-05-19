from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from app.config import Settings, get_settings
from app.services.instruments import InstrumentService

logger = logging.getLogger(__name__)

# Dhan: NSE Index segment — Nifty 50 (SECURITY_ID 13, symbol NIFTY)
NIFTY_EXCHANGE_SEGMENT = "IDX_I"
NIFTY_INSTRUMENT_TYPE = "INDEX"
NIFTY_SYMBOL = "NIFTY"
NIFTY_DISPLAY_NAME = "Nifty 50 Index"
DEFAULT_NIFTY_SECURITY_ID = "13"

ETF_EXCLUDE = ("ETF", "ICICI", "PRU", "MUTUAL", "FUND", "BEES")


@dataclass(frozen=True)
class NiftyInstrument:
    security_id: str
    symbol: str
    display_name: str
    exchange_segment: str
    instrument: str


_cached: Optional[NiftyInstrument] = None


def clear_nifty_cache() -> None:
    global _cached
    _cached = None


def _is_etf_or_derivative_name(name: str) -> bool:
    upper = name.upper()
    return any(token in upper for token in ETF_EXCLUDE)


async def get_nifty_instrument(
    settings: Optional[Settings] = None,
    service: Optional[InstrumentService] = None,
) -> NiftyInstrument:
    """Resolve Nifty 50 **index** only (never ETFs or other NIFTY variants)."""
    global _cached
    if _cached is not None:
        if not _is_etf_or_derivative_name(_cached.display_name):
            return _cached
        clear_nifty_cache()

    settings = settings or get_settings()
    sec_id = settings.nifty_security_id or DEFAULT_NIFTY_SECURITY_ID

    svc = service or InstrumentService()
    found = await svc.find_nifty50_index()
    if found and found.security_id:
        sec_id = found.security_id

    _cached = NiftyInstrument(
        security_id=str(sec_id),
        symbol=found.symbol if found else NIFTY_SYMBOL,
        display_name=NIFTY_DISPLAY_NAME,
        exchange_segment=NIFTY_EXCHANGE_SEGMENT,
        instrument=NIFTY_INSTRUMENT_TYPE,
    )
    logger.info(
        "NIFTY 50 Index: security_id=%s segment=%s",
        _cached.security_id,
        _cached.exchange_segment,
    )
    return _cached
