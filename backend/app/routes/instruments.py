from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.cache.cache_keys import TTL_INSTRUMENTS, instruments_segment_key
from app.cache.redis_cache import RedisCache
from app.clients.dhanhq_client import DhanHQClient
from app.clients.exceptions import DhanHQAPIError
from app.models.market import Instrument, InstrumentsResponse
from app.services.instruments import InstrumentService

router = APIRouter(prefix="/api", tags=["Instruments"])

dhan_client = DhanHQClient()
cache = RedisCache()
service = InstrumentService(cache)


@router.get("/instruments", response_model=InstrumentsResponse)
async def list_instruments(
    exchange: str = Query("NSE", description="NSE, BSE, NFO or segment like NSE_EQ"),
    exchange_segment: Optional[str] = Query(None),
    search: Optional[str] = Query(None, description="Filter by symbol or name"),
    limit: int = Query(50, ge=1, le=200),
) -> InstrumentsResponse:
    """
    Search instruments (from Dhan master CSV) or list by exchange segment via Dhan API.
    """
    segment = exchange_segment or service.resolve_exchange_segment(exchange)

    if search:
        items = await service.search(search, exchange_segment=segment, limit=limit)
        return InstrumentsResponse(
            exchange_segment=segment,
            instruments=items,
            count=len(items),
        )

    cache_key = instruments_segment_key(segment)
    cached = await cache.get(cache_key)
    if cached:
        items = [Instrument(**row) for row in cached[:limit]]
        return InstrumentsResponse(
            exchange_segment=segment,
            instruments=items,
            count=len(items),
        )

    try:
        raw = await dhan_client.get_instruments_segment(segment)
    except DhanHQAPIError as exc:
        if exc.status_code == 401:
            raise HTTPException(
                status_code=401,
                detail=f"{exc}. Complete login at /api/auth/dhan/login",
            ) from exc
        items = await service.list_by_segment(segment, limit=limit)
        if items:
            return InstrumentsResponse(
                exchange_segment=segment,
                instruments=items,
                count=len(items),
            )
        raise HTTPException(status_code=exc.status_code or 502, detail=str(exc)) from exc

    items: list[Instrument] = []
    for row in raw[:limit]:
        if isinstance(row, dict):
            sec = str(row.get("securityId") or row.get("security_id") or "")
            sym = str(row.get("symbol") or row.get("tradingSymbol") or "")
            items.append(
                Instrument(
                    security_id=sec,
                    symbol=sym,
                    display_name=str(row.get("displayName") or sym),
                    exchange_segment=segment,
                    lot_size=int(row.get("lotSize") or 1),
                )
            )

    if items:
        await cache.set(
            cache_key,
            [i.model_dump() for i in items],
            ttl=TTL_INSTRUMENTS,
        )

    return InstrumentsResponse(
        exchange_segment=segment,
        instruments=items,
        count=len(items),
    )


@router.get("/instruments/{security_id}", response_model=Instrument)
async def get_instrument(security_id: str) -> Instrument:
    matches = await service.search(security_id, limit=1)
    if not matches:
        raise HTTPException(status_code=404, detail=f"Instrument {security_id} not found")
    return matches[0]
