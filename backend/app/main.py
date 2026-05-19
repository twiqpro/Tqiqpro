from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes import dhan_auth, historical, indicators, instruments, nifty
from app.websocket.manager import manager as nifty_ws_manager

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dhan_auth.router)
app.include_router(historical.router)
app.include_router(instruments.router)
app.include_router(nifty.router)
app.include_router(indicators.router)


@app.websocket("/ws/nifty")
async def websocket_nifty(
    websocket: WebSocket,
    interval: str = Query("5M", description="1M, 5M, 15M, 1H, 1D"),
) -> None:
    """Realtime NIFTY candles via DhanHQ live feed."""
    await nifty_ws_manager.connect(websocket, timeframe=interval)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await nifty_ws_manager.disconnect(websocket)


@app.get("/health")
async def health_check() -> dict:
    return {
        "status": "ok",
        "environment": settings.environment,
        "version": "1.0.0",
    }


@app.get("/")
async def root() -> dict:
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "health": "/health",
    }
