from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.cache.cache_keys import TTL_HISTORICAL, historical_key
from app.cache.redis_cache import RedisCache
from app.clients.dhanhq_client import DhanHQClient
from app.clients.exceptions import DhanHQAPIError
from app.models.market import HistoricalDataResponse
from app.services.instruments import (
    DEFAULT_EXCHANGE_SEGMENT,
    DEFAULT_INSTRUMENT,
    InstrumentService,
)

router = APIRouter(prefix="/api", tags=["Market Data"])

client = DhanHQClient()
cache = RedisCache()
instruments = InstrumentService(cache)


@router.get("/historical/{symbol}", response_model=HistoricalDataResponse)
async def get_historical_data(
    symbol: str,
    exchange: str = Query("NSE", description="NSE, BSE, NFO, or full segment e.g. NSE_EQ"),
    exchange_segment: Optional[str] = Query(None, alias="exchange_segment"),
    instrument: str = Query(DEFAULT_INSTRUMENT, description="EQUITY, INDEX, FUTIDX, etc."),
    interval: str = Query("1D", description="1M, 5M, 15M, 1H, 1D"),
    limit: int = Query(100, ge=1, le=500),
    from_date: Optional[str] = Query(None, alias="from_date"),
    to_date: Optional[str] = Query(None, alias="to_date"),
    security_id: Optional[str] = Query(None, description="Dhan security ID (skips symbol lookup)"),
    oi: bool = Query(False, description="Include open interest for F&O"),
) -> HistoricalDataResponse:
    """
    Fetch historical OHLC candles for a symbol or security ID.

    Symbol examples: `RELIANCE`, `NIFTY`, or numeric `security_id`.
    """
    segment = exchange_segment or instruments.resolve_exchange_segment(exchange)

    try:
        if security_id:
            sec_id = security_id
            sym = symbol
            inst = instrument
        else:
            sec_id, sym, segment, inst = await instruments.resolve_security_id(
                symbol,
                exchange_segment=segment,
                instrument_type=instrument,
            )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    fd = from_date or ""
    td = to_date or ""
    cache_key = historical_key(sec_id, segment, interval.upper(), fd, td, limit, oi)

    cached = await cache.get(cache_key)
    if cached:
        return HistoricalDataResponse(**cached)

    try:
        candles = await client.get_historical_data(
            sec_id,
            segment,
            inst,
            interval,
            from_date=from_date,
            to_date=to_date,
            limit=limit,
            include_oi=oi,
        )
    except DhanHQAPIError as exc:
        status = exc.status_code or 502
        if status == 401:
            raise HTTPException(
                status_code=401,
                detail=f"{exc}. Complete login at /api/auth/dhan/login",
            ) from exc
        raise HTTPException(status_code=status, detail=str(exc)) from exc

    if not candles:
        raise HTTPException(
            status_code=404,
            detail=f"No candle data for {sym} ({sec_id}) in range",
        )

    response = HistoricalDataResponse(
        symbol=sym,
        security_id=sec_id,
        exchange_segment=segment,
        interval=interval.upper(),
        candles=candles,
        count=len(candles),
    )
    await cache.set(cache_key, response.model_dump(), ttl=TTL_HISTORICAL)
    return response
