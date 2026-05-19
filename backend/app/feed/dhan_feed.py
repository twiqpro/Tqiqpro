from __future__ import annotations

import asyncio
import json
import logging
from typing import Awaitable, Callable, Optional
from urllib.parse import urlencode

import websockets
from websockets.client import WebSocketClientProtocol

from app.auth.dhanhq_oauth import DhanHQAuthError, DhanHQOAuth
from app.config import Settings, get_settings
from app.feed.binary_parser import MarketTick, parse_tick
from app.market.nifty import NiftyInstrument

logger = logging.getLogger(__name__)

OnTickCallback = Callable[[MarketTick], Awaitable[None]]

# Subscribe — Ticker packet (best for Nifty index LTP; quote mode adds noise)
REQUEST_SUBSCRIBE_TICKER = 15
REQUEST_DISCONNECT = 12


class DhanFeedClient:
    """Single-connection client to DhanHQ live market feed."""

    def __init__(
        self,
        instrument: NiftyInstrument,
        settings: Optional[Settings] = None,
        oauth: Optional[DhanHQOAuth] = None,
    ) -> None:
        self.instrument = instrument
        self.settings = settings or get_settings()
        self.oauth = oauth or DhanHQOAuth(self.settings)
        self._ws: Optional[WebSocketClientProtocol] = None
        self._task: Optional[asyncio.Task] = None
        self._running = False

    def _feed_url(self) -> str:
        token = self.oauth.get_stored_token()
        if not token:
            raise DhanHQAuthError("Not authenticated for live feed")
        params = urlencode(
            {
                "version": "2",
                "token": token.access_token,
                "clientId": token.dhan_client_id,
                "authType": "2",
            }
        )
        base = self.settings.nifty_feed_url.rstrip("/")
        return f"{base}?{params}"

    async def connect(self) -> None:
        url = self._feed_url()
        self._ws = await websockets.connect(url, ping_interval=20, ping_timeout=40)
        logger.info("Connected to Dhan live feed for NIFTY")

    async def subscribe_quote(self) -> None:
        if not self._ws:
            raise RuntimeError("WebSocket not connected")
        payload = {
            "RequestCode": REQUEST_SUBSCRIBE_TICKER,
            "InstrumentCount": 1,
            "InstrumentList": [
                {
                    "ExchangeSegment": self.instrument.exchange_segment,
                    "SecurityId": str(self.instrument.security_id),
                }
            ],
        }
        await self._ws.send(json.dumps(payload))
        logger.info(
            "Subscribed NIFTY quote feed: %s / %s",
            self.instrument.exchange_segment,
            self.instrument.security_id,
        )

    async def listen(self, on_tick: OnTickCallback) -> None:
        if not self._ws:
            raise RuntimeError("WebSocket not connected")

        self._running = True
        while self._running and self._ws:
            try:
                message = await self._ws.recv()
                if isinstance(message, str):
                    logger.debug("Feed text message: %s", message[:200])
                    continue
                tick = parse_tick(message)
                if tick:
                    await on_tick(tick)
            except websockets.ConnectionClosed:
                logger.warning("Dhan feed connection closed")
                break
            except Exception as exc:
                logger.exception("Feed listen error: %s", exc)
                await asyncio.sleep(1)

    async def disconnect(self) -> None:
        self._running = False
        if self._ws:
            try:
                await self._ws.send(json.dumps({"RequestCode": REQUEST_DISCONNECT}))
                await self._ws.close()
            except Exception:
                pass
            self._ws = None

    async def run_with_reconnect(
        self,
        on_tick: OnTickCallback,
        *,
        max_retries: int = 5,
    ) -> None:
        delay = 2.0
        for attempt in range(max_retries):
            try:
                await self.connect()
                await self.subscribe_quote()
                await self.listen(on_tick)
            except DhanHQAuthError:
                raise
            except Exception as exc:
                logger.warning("Feed reconnect attempt %s: %s", attempt + 1, exc)
            finally:
                await self.disconnect()

            if not self._running:
                break
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)
