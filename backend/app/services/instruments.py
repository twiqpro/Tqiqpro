from __future__ import annotations

import csv
import io
import logging
from typing import Optional

import httpx

from app.cache.cache_keys import INSTRUMENTS_CSV_KEY, TTL_INSTRUMENT_CSV, instrument_search_key
from app.cache.redis_cache import RedisCache
from app.models.market import Instrument

logger = logging.getLogger(__name__)

INSTRUMENT_CSV_URL = "https://images.dhan.co/api-data/api-scrip-master-detailed.csv"

# Common defaults for index / equity lookup
DEFAULT_EXCHANGE_SEGMENT = "NSE_EQ"
DEFAULT_INSTRUMENT = "EQUITY"

# Map short exchange names from plan to Dhan exchange_segment
EXCHANGE_SEGMENT_ALIASES = {
    "NSE": "NSE_EQ",
    "BSE": "BSE_EQ",
    "NFO": "NSE_FNO",
    "BFO": "BSE_FNO",
    "MCX": "MCX_COMM",
}

SEGMENT_TO_SUFFIX = {"E": "EQ", "D": "FNO", "C": "CURR", "M": "COMM", "I": "IDX"}


def exchange_segment_from_row(exch: str, seg: str) -> str:
    """Map CSV EXCH_ID + SEGMENT to Dhan exchangeSegment (e.g. NSE + I → IDX_I)."""
    if seg == "I":
        return "IDX_I"
    suffix = SEGMENT_TO_SUFFIX.get(seg, seg)
    return f"{exch}_{suffix}"


class InstrumentService:
    def __init__(self, cache: Optional[RedisCache] = None) -> None:
        self.cache = cache or RedisCache()
        self._rows: Optional[list[dict[str, str]]] = None

    async def _load_csv_rows(self) -> list[dict[str, str]]:
        if self._rows is not None:
            return self._rows

        cached = await self.cache.get(INSTRUMENTS_CSV_KEY)
        if cached and isinstance(cached, list):
            self._rows = cached
            return self._rows

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.get(INSTRUMENT_CSV_URL)
            response.raise_for_status()
            text = response.text

        reader = csv.DictReader(io.StringIO(text))
        rows = [dict(row) for row in reader]
        await self.cache.set(INSTRUMENTS_CSV_KEY, rows, ttl=TTL_INSTRUMENT_CSV)
        self._rows = rows
        logger.info("Loaded %s instruments from Dhan CSV", len(rows))
        return rows

    @staticmethod
    def _row_to_instrument(row: dict[str, str], exchange_segment: str = "") -> Instrument:
        security_id = (
            row.get("SEM_SMST_SECURITY_ID")
            or row.get("SECURITY_ID")
            or row.get("security_id")
            or ""
        )
        symbol = (
            row.get("SEM_TRADING_SYMBOL")
            or row.get("SYMBOL_NAME")
            or row.get("SM_SYMBOL_NAME")
            or ""
        )
        display = row.get("SEM_CUSTOM_SYMBOL") or row.get("DISPLAY_NAME") or symbol
        exchange = row.get("SEM_EXM_EXCH_ID") or row.get("EXCH_ID") or ""
        segment = row.get("SEM_SEGMENT") or row.get("SEGMENT") or ""
        lot_raw = row.get("SEM_LOT_UNITS") or row.get("LOT_SIZE") or "1"
        try:
            lot_size = int(float(lot_raw))
        except (TypeError, ValueError):
            lot_size = 1

        return Instrument(
            security_id=str(security_id),
            symbol=symbol.strip(),
            display_name=display.strip(),
            exchange=exchange.strip(),
            segment=segment.strip(),
            exchange_segment=exchange_segment,
            instrument_type=(
                row.get("SEM_INSTRUMENT_NAME") or row.get("INSTRUMENT") or ""
            ).strip(),
            lot_size=lot_size,
        )

    def resolve_exchange_segment(self, exchange: str) -> str:
        upper = exchange.upper().replace("-", "_")
        if "_" in upper and upper.startswith(("NSE", "BSE", "MCX")):
            return upper
        return EXCHANGE_SEGMENT_ALIASES.get(upper, DEFAULT_EXCHANGE_SEGMENT)

    async def search(
        self,
        query: str,
        *,
        exchange_segment: Optional[str] = None,
        limit: int = 50,
    ) -> list[Instrument]:
        query_upper = query.strip().upper()
        if not query_upper:
            return []

        cache_key = instrument_search_key(exchange_segment or "ALL", query_upper)
        cached = await self.cache.get(cache_key)
        if cached:
            return [Instrument(**item) for item in cached]

        rows = await self._load_csv_rows()
        results: list[Instrument] = []

        for row in rows:
            symbol = (
                row.get("SEM_TRADING_SYMBOL")
                or row.get("SYMBOL_NAME")
                or row.get("SM_SYMBOL_NAME")
                or ""
            ).upper()
            display = (row.get("SEM_CUSTOM_SYMBOL") or row.get("DISPLAY_NAME") or "").upper()
            sec_id = str(
                row.get("SEM_SMST_SECURITY_ID")
                or row.get("SECURITY_ID")
                or ""
            )

            if query_upper not in symbol and query_upper not in display:
                if query_upper != sec_id:
                    continue

            exch = row.get("SEM_EXM_EXCH_ID") or row.get("EXCH_ID") or "NSE"
            seg = row.get("SEM_SEGMENT") or row.get("SEGMENT") or "E"
            es = exchange_segment_from_row(exch, seg)

            if exchange_segment and es != exchange_segment:
                continue

            results.append(self._row_to_instrument(row, es))
            if len(results) >= limit:
                break

        await self.cache.set(
            cache_key,
            [r.model_dump() for r in results],
            ttl=TTL_INSTRUMENT_CSV,
        )
        return results

    async def find_nifty50_index(self) -> Optional[Instrument]:
        """Return the official NSE Nifty 50 index (not ETFs or sub-indices)."""
        rows = await self._load_csv_rows()
        candidates: list[Instrument] = []

        for row in rows:
            inst = (row.get("INSTRUMENT") or row.get("SEM_INSTRUMENT_NAME") or "").upper()
            seg = row.get("SEGMENT") or row.get("SEM_SEGMENT") or ""
            exch = row.get("EXCH_ID") or row.get("SEM_EXM_EXCH_ID") or ""

            if inst != "INDEX" or seg != "I" or exch not in ("NSE", "IDX"):
                continue

            display = (row.get("DISPLAY_NAME") or row.get("SEM_CUSTOM_SYMBOL") or "").strip()
            symbol = (
                row.get("SYMBOL_NAME")
                or row.get("SEM_TRADING_SYMBOL")
                or ""
            ).strip()
            combined = f"{display} {symbol}".upper()

            if any(x in combined for x in ("ETF", "ICICI", "PRU", "BANK", "MID", "SMALL", "FIN")):
                continue

            display_upper = display.upper()
            symbol_upper = symbol.upper()

            is_nifty50 = display_upper == "NIFTY 50" or (
                symbol_upper == "NIFTY" and display_upper in ("NIFTY 50", "NIFTY")
            )
            if not is_nifty50:
                continue

            candidates.append(
                self._row_to_instrument(row, exchange_segment_from_row(exch, seg))
            )

        if not candidates:
            return None

        # Prefer exact "Nifty 50" label, then security_id 13
        candidates.sort(
            key=lambda c: (
                0 if c.display_name.upper() == "NIFTY 50" else 1,
                0 if c.security_id == "13" else 1,
            )
        )
        return candidates[0]

    async def list_by_segment(
        self,
        exchange_segment: str,
        *,
        limit: int = 50,
    ) -> list[Instrument]:
        cache_key = f"instruments:list:{exchange_segment}:{limit}"
        cached = await self.cache.get(cache_key)
        if cached:
            return [Instrument(**item) for item in cached]

        rows = await self._load_csv_rows()
        seg_map = {"EQ": "E", "FNO": "D", "CURR": "C", "COMM": "M"}
        if exchange_segment == "IDX_I" or exchange_segment.startswith("IDX"):
            exch, seg_code = "IDX", "I"
        else:
            parts = exchange_segment.split("_", 1)
            exch = parts[0] if parts else "NSE"
            seg_code = seg_map.get(parts[1], "E") if len(parts) > 1 else "E"

        results: list[Instrument] = []
        for row in rows:
            row_exch = row.get("SEM_EXM_EXCH_ID") or row.get("EXCH_ID") or ""
            row_seg = row.get("SEM_SEGMENT") or row.get("SEGMENT") or ""
            if row_exch != exch or row_seg != seg_code:
                continue
            results.append(self._row_to_instrument(row, exchange_segment))
            if len(results) >= limit:
                break

        await self.cache.set(
            cache_key,
            [r.model_dump() for r in results],
            ttl=TTL_INSTRUMENT_CSV,
        )
        return results

    async def resolve_security_id(
        self,
        identifier: str,
        *,
        exchange_segment: str = DEFAULT_EXCHANGE_SEGMENT,
        instrument_type: str = DEFAULT_INSTRUMENT,
    ) -> tuple[str, str, str, str]:
        """
        Resolve symbol or security_id to (security_id, symbol, exchange_segment, instrument).
        """
        if identifier.isdigit():
            matches = await self.search(identifier, exchange_segment=exchange_segment, limit=1)
            symbol = matches[0].symbol if matches else identifier
            return identifier, symbol, exchange_segment, instrument_type

        matches = await self.search(identifier, exchange_segment=exchange_segment, limit=5)
        if not matches:
            matches = await self.search(identifier, limit=5)

        if not matches:
            raise ValueError(f"No instrument found for '{identifier}'")

        exact = next(
            (m for m in matches if m.symbol.upper() == identifier.upper()),
            matches[0],
        )
        inst = exact.instrument_type or instrument_type
        return exact.security_id, exact.symbol, exact.exchange_segment or exchange_segment, inst
