# Market Signal Scanner

Market Signal Scanner is a personal-use web application that flags unusual market activity around selected stock tickers. It identifies anomalies; it does not claim to prove insider trading or illegal conduct.

> This tool identifies unusual market activity. It does not prove insider trading or illegal conduct.

## Features

- Add and remove tickers from a watchlist.
- Pull daily price and volume data from Polygon.io when an API key is configured.
- Calculate 20-day and 30-day average share volume.
- Flag share volume spikes when the latest volume is more than 3x the 30-day average.
- Calculate price move z-score against recent daily-return volatility.
- Pull options snapshot data when available and flag unusual options activity when volume is more than 5x normal or exceeds open interest.
- Pull recent SEC EDGAR Form 4 and 8-K filings.
- Pull recent company headlines through News API.
- Generate a 0-100 suspicion score and plain-English anomaly explanation.
- Run a scheduled daily background scan for all selected tickers.

## Stack

- Frontend: Next.js app router with TypeScript
- Backend: Python FastAPI, SQLAlchemy, APScheduler
- Database: PostgreSQL
- Market data: Polygon.io-compatible integration with deterministic demo fallback
- Filings: SEC EDGAR submissions API
- News: News API-compatible integration with demo fallback

## Quick start with Docker Compose

1. Copy the environment template:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and add keys if you have them:

   ```bash
   POLYGON_API_KEY=your_polygon_key
   NEWS_API_KEY=your_newsapi_key
   SEC_USER_AGENT=MarketSignalScanner personal-use your-email@example.com
   ```

   Leave `ALLOW_DEMO_DATA=true` to use deterministic demo data for missing providers.

3. Start the app:

   ```bash
   docker compose up --build
   ```

4. Open:

   - Frontend: http://localhost:3000
   - Backend docs: http://localhost:8000/docs

## Local development

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg://market:market@localhost:5432/market_signal_scanner
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Database

Schema and seed data live in `db/schema.sql` and `db/seed.sql`. Seed tickers are:

- AAPL
- MSFT
- NVDA
- TSLA
- AMZN

The backend also creates tables on startup and inserts the same example tickers if they do not already exist.

## API overview

- `GET /health` - backend health check
- `GET /api/disclaimer` - required disclaimer text
- `GET /api/watchlist` - list selected tickers
- `POST /api/watchlist` - add a ticker, for example `{ "ticker": "AAPL" }`
- `DELETE /api/watchlist/{ticker}` - remove a ticker
- `POST /api/scan` - run a scan for the full watchlist
- `POST /api/scan/{ticker}` - add if needed and scan one ticker
- `GET /api/signals` - latest scan rows ordered by date and suspicion score

## Scoring notes

The suspicion score is intentionally an anomaly score, not an accusation. It combines:

- 30-day volume multiple
- absolute price move z-score
- unusual options activity
- recent Form 4 or 8-K filings
- recent headlines

Review the generated explanation and source links before drawing any conclusion.
