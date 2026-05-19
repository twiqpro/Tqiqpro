"""
Parse DhanHQ live feed binary packets (little-endian).

Docs: https://dhanhq.co/docs/v2/live-market-feed/
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Optional


@dataclass
class FeedHeader:
    feed_code: int
    message_length: int
    exchange_segment: int
    security_id: int


@dataclass
class MarketTick:
    security_id: int
    price: float
    volume: int
    timestamp: int
    open_interest: Optional[int] = None


def parse_header(data: bytes) -> Optional[FeedHeader]:
    if len(data) < 8:
        return None
    feed_code, msg_len, exchange, security_id = struct.unpack_from("<BhBi", data, 0)
    return FeedHeader(feed_code, msg_len, exchange, security_id)


def _parse_ltp_ltt(data: bytes, header: FeedHeader) -> Optional[MarketTick]:
    """Index (1) and Ticker (2) packets: LTP + LTT only."""
    if len(data) < 16:
        return None
    ltp, ltt = struct.unpack_from("<fi", data, 8)
    return MarketTick(
        security_id=header.security_id,
        price=float(ltp),
        volume=0,
        timestamp=int(ltt),
    )


def _parse_quote(data: bytes, header: FeedHeader) -> Optional[MarketTick]:
    """Quote (4): LTP at bytes 9-12 (0-indexed 8-11)."""
    if len(data) < 18:
        return None
    ltp, _ltq, ltt = struct.unpack_from("<fhi", data, 8)
    volume = 0
    if len(data) >= 26:
        volume = int(struct.unpack_from("<i", data, 22)[0])
    return MarketTick(
        security_id=header.security_id,
        price=float(ltp),
        volume=volume,
        timestamp=int(ltt),
    )


def parse_tick(data: bytes) -> Optional[MarketTick]:
    header = parse_header(data)
    if not header:
        return None

    code = header.feed_code

    # Index (1) or Ticker (2) — last traded price
    if code in (1, 2):
        return _parse_ltp_ltt(data, header)

    # Quote (4)
    if code == 4:
        return _parse_quote(data, header)

    # Prev close (6) — must NOT update live candles (previous session close only)
    if code == 6:
        return None

    # OI (5) — no price
    if code == 5:
        return None

    # Full packet (8)
    if code == 8 and len(data) >= 18:
        ltp, _ltq, ltt, _atp, volume, _sell, _buy, oi = struct.unpack_from(
            "<fhifiii", data, 8
        )
        return MarketTick(
            security_id=header.security_id,
            price=float(ltp),
            volume=int(volume),
            timestamp=int(ltt),
            open_interest=int(oi) if oi else None,
        )

    return None
