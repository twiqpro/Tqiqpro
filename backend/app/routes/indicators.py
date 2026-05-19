from __future__ import annotations

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.indicators.ema import calculate_emas

router = APIRouter(prefix="/api/indicators", tags=["Indicators"])

DEFAULT_PERIODS = [9, 20]


class CandleInput(BaseModel):
    close: float
    timestamp: Optional[int] = None


class EMARequest(BaseModel):
    candles: list[CandleInput]
    periods: list[int] = Field(default_factory=lambda: list(DEFAULT_PERIODS))


class EMAResponse(BaseModel):
    periods: list[int]
    ema: dict[str, list[Optional[float]]] = Field(default_factory=dict)


@router.post("/ema", response_model=EMAResponse)
async def compute_ema(body: EMARequest) -> EMAResponse:
    """Calculate EMA lines for supplied candle closes."""
    closes = [c.close for c in body.candles]
    periods = body.periods or DEFAULT_PERIODS
    ema_map = calculate_emas(closes, periods)

    return EMAResponse(periods=periods, ema=ema_map)
