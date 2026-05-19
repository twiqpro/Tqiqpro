from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.auth.dhanhq_oauth import DhanHQAuthError
from app.clients.dhanhq_client import DhanHQClient
from app.clients.exceptions import DhanHQAPIError
from app.config import get_settings
from app.indicators.ema import calculate_emas
from app.indicators.oi_profile import build_oi_profile
from app.indicators.open_interest import calculate_oi_levels
from app.market.nifty import NIFTY_SYMBOL, get_nifty_instrument
from app.market.nifty_futures import get_nifty_futures_instrument
from app.market.nifty_options import fetch_nifty_option_chain, get_nearest_nifty_expiry
from app.models.market import HistoricalDataResponse

EMA_PERIODS = [9, 20]

router = APIRouter(prefix="/api/nifty", tags=["NIFTY"])
_settings = get_settings()

dhan = DhanHQClient()


@router.get("/config")
async def nifty_config() -> dict:
    """NIFTY 50 instrument metadata for chart + websocket."""
    try:
        inst = await get_nifty_instrument()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {
        "symbol": NIFTY_SYMBOL,
        "security_id": inst.security_id,
        "exchange_segment": inst.exchange_segment,
        "instrument": inst.instrument,
        "display_name": inst.display_name,
        "default_interval": _settings.nifty_default_interval,
        "websocket_url": "/ws/nifty",
    }


@router.get("/historical", response_model=HistoricalDataResponse)
async def nifty_historical(
    interval: str = "5M",
    limit: int = 200,
    oi: bool = False,
) -> HistoricalDataResponse:
    """Historical OHLC for NIFTY 50 only."""
    try:
        inst = await get_nifty_instrument()
        candles = await dhan.get_historical_data(
            inst.security_id,
            inst.exchange_segment,
            inst.instrument,
            interval,
            limit=limit,
            include_oi=oi,
        )
    except DhanHQAuthError as exc:
        raise HTTPException(
            status_code=401,
            detail=f"{exc}. Login at /api/auth/dhan/login",
        ) from exc
    except DhanHQAPIError as exc:
        raise HTTPException(status_code=exc.status_code or 502, detail=str(exc)) from exc

    if not candles:
        raise HTTPException(status_code=404, detail="No NIFTY historical data")

    return HistoricalDataResponse(
        symbol=inst.symbol,
        security_id=inst.security_id,
        exchange_segment=inst.exchange_segment,
        interval=interval.upper(),
        candles=candles,
        count=len(candles),
    )


@router.get("/ema")
async def nifty_ema(
    interval: str = "5M",
    limit: int = 200,
) -> dict:
    """EMA 9 / 20 for Nifty 50 historical candles (chart-ready)."""
    hist = await nifty_historical(interval=interval, limit=limit)
    closes = [c.close for c in hist.candles]
    times = [c.timestamp for c in hist.candles]
    ema_map = calculate_emas(closes, EMA_PERIODS)

    series: dict[str, list[dict]] = {}
    for key, values in ema_map.items():
        points = []
        for t, v in zip(times, values):
            if v is not None:
                points.append({"time": t, "value": round(v, 2)})
        series[key] = points

    return {
        "symbol": hist.symbol,
        "interval": hist.interval,
        "periods": EMA_PERIODS,
        "series": series,
    }


@router.get("/oi-profile")
async def nifty_oi_profile(
    step: float = 50.0,
    range_strikes: int = 8,
) -> dict:
    """
    Strike-wise call/put OI profile from Dhan option chain (Nifty index options).
    Used for the horizontal OI histogram on the right of the chart.
    """
    index = await get_nifty_instrument()
    expiry = await get_nearest_nifty_expiry()
    if not expiry:
        return {
            "symbol": index.symbol,
            "strikes": [],
            "message": "No option expiries available",
        }

    try:
        chain = await fetch_nifty_option_chain(expiry)
    except (DhanHQAuthError, DhanHQAPIError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if not chain.get("oc"):
        return {
            "symbol": index.symbol,
            "expiry": expiry,
            "strikes": [],
            "message": "Option chain empty",
        }

    index_hist = await nifty_historical(interval="5M", limit=5)
    spot = (
        float(chain.get("last_price") or 0)
        or (index_hist.candles[-1].close if index_hist.candles else 0)
    )

    profile = build_oi_profile(chain, spot=spot, step=step, range_strikes=range_strikes)
    return {
        "symbol": index.symbol,
        "expiry": expiry,
        **profile,
    }


@router.get("/oi-levels")
async def nifty_oi_levels(
    interval: str = "5M",
    limit: int = 200,
) -> dict:
    """
    OI-based support/resistance levels from nearest Nifty futures contract.
    Shown on the index chart when OI data is available.
    """
    index = await get_nifty_instrument()
    fut = await get_nifty_futures_instrument()
    if not fut:
        return {
            "symbol": index.symbol,
            "levels": [],
            "message": "Nifty futures contract not found for OI",
        }

    try:
        candles = await dhan.get_historical_data(
            fut.security_id,
            fut.exchange_segment,
            fut.instrument,
            interval,
            limit=limit,
            include_oi=True,
        )
    except (DhanHQAuthError, DhanHQAPIError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    index_hist = await nifty_historical(interval=interval, limit=5)
    current = index_hist.candles[-1].close if index_hist.candles else 0

    oi_candles = [
        {
            "close": c.close,
            "open_interest": c.open_interest or 0,
        }
        for c in candles
        if c.open_interest
    ]

    levels = calculate_oi_levels(oi_candles, current_price=current)
    return {
        "symbol": index.symbol,
        "futures_symbol": fut.display_name,
        "futures_security_id": fut.security_id,
        "current_price": current,
        "levels": levels,
    }
