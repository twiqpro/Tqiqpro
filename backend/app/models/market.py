from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class CandleData(BaseModel):
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: int = 0
    open_interest: Optional[int] = None


class Instrument(BaseModel):
    security_id: str
    symbol: str
    display_name: str = ""
    exchange: str = ""
    segment: str = ""
    exchange_segment: str = ""
    instrument_type: str = ""
    lot_size: int = 1


class HistoricalDataResponse(BaseModel):
    symbol: str
    security_id: str
    exchange_segment: str
    interval: str
    candles: list[CandleData]
    count: int = Field(description="Number of candles returned")


class InstrumentsResponse(BaseModel):
    exchange_segment: Optional[str] = None
    instruments: list[Instrument]
    count: int
