TTL_HISTORICAL = 3600  # 1 hour
TTL_INSTRUMENTS = 86400  # 24 hours
TTL_INSTRUMENT_CSV = 86400

INSTRUMENTS_CSV_KEY = "instruments:csv:detailed"


def historical_key(
    security_id: str,
    exchange_segment: str,
    interval: str,
    from_date: str,
    to_date: str,
    limit: int,
    include_oi: bool,
) -> str:
    return (
        f"historical:{security_id}:{exchange_segment}:{interval}:"
        f"{from_date}:{to_date}:{limit}:{include_oi}"
    )


def instruments_segment_key(exchange_segment: str) -> str:
    return f"instruments:segment:{exchange_segment}"


def instrument_search_key(exchange_segment: str, query: str) -> str:
    return f"instruments:search:{exchange_segment}:{query.lower()}"
