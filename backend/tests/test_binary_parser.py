import struct

from app.feed.binary_parser import parse_tick


def test_parse_ticker_packet() -> None:
    # Header: code=2, len=8, exch=0, sec=13
    header = struct.pack("<BhBi", 2, 8, 0, 13)
    body = struct.pack("<fi", 24500.5, 1_700_000_000)
    tick = parse_tick(header + body)
    assert tick is not None
    assert tick.price == 24500.5
    assert tick.security_id == 13


def test_prev_close_packet_does_not_emit_tick() -> None:
    """Prev close (code 6) must not update live candles."""
    header = struct.pack("<BhBi", 6, 8, 0, 13)
    body = struct.pack("<fi", 23618.0, 0)
    assert parse_tick(header + body) is None
