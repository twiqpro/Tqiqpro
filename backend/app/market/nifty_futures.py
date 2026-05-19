from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from app.services.instruments import InstrumentService

logger = logging.getLogger(__name__)

NFO_SEGMENT = "NSE_FNO"
FUT_INSTRUMENT = "FUTIDX"


@dataclass(frozen=True)
class NiftyFuturesInstrument:
    security_id: str
    symbol: str
    display_name: str
    exchange_segment: str = NFO_SEGMENT
    instrument: str = FUT_INSTRUMENT
    expiry: str = ""


_cached: Optional[NiftyFuturesInstrument] = None


def _parse_expiry(value: str) -> datetime:
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value.strip()[:19], fmt)
        except ValueError:
            continue
    return datetime.max


async def get_nifty_futures_instrument(
    service: Optional[InstrumentService] = None,
) -> Optional[NiftyFuturesInstrument]:
    """Nearest Nifty index futures contract (for OI data)."""
    global _cached
    if _cached is not None:
        return _cached

    svc = service or InstrumentService()
    rows = await svc._load_csv_rows()
    candidates: list[tuple[datetime, NiftyFuturesInstrument]] = []

    for row in rows:
        inst = (row.get("INSTRUMENT") or row.get("SEM_INSTRUMENT_NAME") or "").upper()
        if inst != FUT_INSTRUMENT:
            continue

        underlying = (
            row.get("UNDERLYING_SYMBOL")
            or row.get("SYMBOL_NAME")
            or row.get("SEM_TRADING_SYMBOL")
            or ""
        ).upper()
        display = (row.get("DISPLAY_NAME") or row.get("SEM_CUSTOM_SYMBOL") or "").upper()

        if "NIFTY" not in f"{underlying} {display}":
            continue
        if any(x in f"{underlying} {display}" for x in ("BANK", "FIN", "MID", "SMALL")):
            continue

        sec_id = str(row.get("SECURITY_ID") or row.get("SEM_SMST_SECURITY_ID") or "")
        if not sec_id:
            continue

        expiry_raw = row.get("SM_EXPIRY_DATE") or row.get("SEM_EXPIRY_DATE") or ""
        expiry_dt = _parse_expiry(expiry_raw) if expiry_raw else datetime.max

        candidates.append(
            (
                expiry_dt,
                NiftyFuturesInstrument(
                    security_id=sec_id,
                    symbol=underlying or "NIFTY",
                    display_name=(row.get("DISPLAY_NAME") or row.get("SEM_CUSTOM_SYMBOL") or "Nifty Fut").strip(),
                    expiry=str(expiry_raw),
                ),
            )
        )

    if not candidates:
        logger.warning("No Nifty FUTIDX contract found for OI")
        return None

    candidates.sort(key=lambda x: x[0])
    now = datetime.now()
    future = [c for c in candidates if c[0] >= now.replace(hour=0, minute=0, second=0, microsecond=0)]
    pick = future[0] if future else candidates[0]
    _cached = pick[1]
    logger.info("Nifty futures for OI: %s (id=%s)", _cached.display_name, _cached.security_id)
    return _cached
