# Market Structure Chart Engine — MVP

Realtime market structure visualization: candlesticks, EMA, volume, and open interest. Built for embeddable React Native WebView use with **DhanHQ** data.

## Stack

| Layer | Tech |
|-------|------|
| Frontend | Next.js, TypeScript, Tailwind, TradingView Lightweight Charts |
| Backend | FastAPI, WebSockets, Redis |
| Data | DhanHQ API |

## Project structure

```
├── frontend/          # Next.js chart UI
├── backend/           # FastAPI API + WebSocket
├── scripts/           # Dev startup scripts
├── docker-compose.yml # Redis (local)
└── Plan.md            # Full phased roadmap
```

## Quick start

### 1. Environment

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
```

Copy env files and add **API key + secret** from [web.dhan.co](https://web.dhan.co) → My Profile → Access DhanHQ APIs → **API key** tab.

| Variable | Description |
|----------|-------------|
| `DHANHQ_APP_ID` | API key (`app_id`) |
| `DHANHQ_APP_SECRET` | API secret |
| `DHANHQ_CLIENT_ID` | Your Dhan client ID |
| `DHANHQ_REDIRECT_URL` | Must match redirect URL registered with the API key (default: `http://localhost:8000/api/auth/dhan/callback`) |

**One-time login** (backend must be running):

1. Open http://localhost:8000/api/auth/dhan/login  
2. Sign in on Dhan’s page  
3. After redirect, the access token is saved to `backend/.dhan_token.json` (~24h validity)

Check status: http://localhost:8000/api/auth/dhan/status  

You do **not** paste access tokens into `.env` — only API key + secret.

### Phase 2 API (after login)

| Endpoint | Description |
|----------|-------------|
| `GET /api/historical/{symbol}?interval=1D&limit=100` | OHLC candles |
| `GET /api/instruments?search=RELIANCE` | Search instruments |
| `GET /api/instruments/{security_id}` | Instrument by ID |

Examples:

```bash
curl "http://localhost:8000/api/historical/RELIANCE?interval=1D&limit=30"
curl "http://localhost:8000/api/instruments?search=NIFTY&limit=10"
curl "http://localhost:8000/api/historical/1333?security_id=1333&interval=5M"
```

Intervals: `1M`, `5M`, `15M`, `1H`, `1D`. Add `&oi=true` for F&O open interest.

### Phase 3 — NIFTY live chart

The app is **NIFTY 50 only**. Historical data loads on open; live candles stream over WebSocket from DhanHQ.

| Endpoint | Description |
|----------|-------------|
| `GET /api/nifty/config` | NIFTY security_id + segment |
| `GET /api/nifty/historical?interval=1M` | NIFTY OHLC history |
| `WS /ws/nifty?interval=1M` | Realtime candle updates |

```bash
./scripts/dev-backend.sh
./scripts/dev-frontend.sh
# open http://localhost:3000
```

Requires: API key login + **Dhan Data API** subscription for live feed.

### 2. Redis (optional for Phase 1)

```bash
docker compose up -d redis
# or: ./scripts/dev-redis.sh
```

### 3. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
# or from repo root: ./scripts/dev-backend.sh
```

Health check: http://localhost:8000/health  
API docs: http://localhost:8000/docs

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
# or from repo root: ./scripts/dev-frontend.sh
```

Open http://localhost:3000

### 5. Test DhanHQ connectivity

After completing login (step 1 above):

```bash
cd backend
source .venv/bin/activate
pytest tests/test_dhanhq_connection.py -v -s
```

## Implementation phases

See [Plan.md](./Plan.md) for the full roadmap:

1. **Phase 1** — Foundation ✅
2. **Phase 2** — DhanHQ REST + historical API ✅
3. **Phase 3** — Charting (Lightweight Charts)
4. **Phase 4** — EMA indicators
5. **Phase 5** — Volume & OI
6. **Phase 6–7** — WebSocket realtime
7. **Phase 8** — Mobile WebView bridge
8. **Phase 9–10** — Deploy & QA

## References

- [DhanHQ API v2](https://dhanhq.co/docs/v2/)
- [TradingView Lightweight Charts](https://tradingview.github.io/lightweight-charts/)
