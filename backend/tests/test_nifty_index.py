import pytest

from app.market.nifty import (
    DEFAULT_NIFTY_SECURITY_ID,
    NIFTY_DISPLAY_NAME,
    get_nifty_instrument,
)
from app.services.instruments import InstrumentService


@pytest.mark.asyncio
async def test_find_nifty50_index_not_etf() -> None:
    svc = InstrumentService()
    inst = await svc.find_nifty50_index()
    assert inst is not None
    assert inst.security_id == DEFAULT_NIFTY_SECURITY_ID
    assert "ETF" not in inst.display_name.upper()
    assert "ICICI" not in inst.display_name.upper()


@pytest.mark.asyncio
async def test_get_nifty_instrument_metadata() -> None:
    inst = await get_nifty_instrument()
    assert inst.security_id == "13"
    assert inst.display_name == NIFTY_DISPLAY_NAME
    assert inst.exchange_segment == "IDX_I"
    assert inst.instrument == "INDEX"
