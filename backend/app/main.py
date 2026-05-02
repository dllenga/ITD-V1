from __future__ import annotations

from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import SignalScan, WatchlistTicker
from app.schemas import DISCLAIMER, ScanResponse, SignalRead, WatchlistItemCreate, WatchlistItemRead
from app.services.scanner import SignalScanner

scanner = SignalScanner()
scheduler = BackgroundScheduler(timezone="UTC")
SEED_TICKERS = ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN"]


def init_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = set(db.scalars(select(WatchlistTicker.ticker)).all())
        for ticker in SEED_TICKERS:
            if ticker not in existing:
                db.add(WatchlistTicker(ticker=ticker))
        db.commit()


def run_scheduled_scan() -> None:
    with SessionLocal() as db:
        scanner.scan_watchlist(db)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    if settings.auto_start_scheduler and not scheduler.running:
        scheduler.add_job(
            run_scheduled_scan,
            "cron",
            hour=settings.scanner_cron_hour,
            minute=settings.scanner_cron_minute,
            id="daily-watchlist-scan",
            replace_existing=True,
        )
        scheduler.start()
    yield
    if scheduler.running:
        scheduler.shutdown(wait=False)


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get(f"{settings.api_prefix}/disclaimer")
def disclaimer() -> dict[str, str]:
    return {"disclaimer": DISCLAIMER}


@app.get(f"{settings.api_prefix}/watchlist", response_model=list[WatchlistItemRead])
def list_watchlist(db: Session = Depends(get_db)):
    return db.scalars(select(WatchlistTicker).order_by(WatchlistTicker.ticker)).all()


@app.post(f"{settings.api_prefix}/watchlist", response_model=WatchlistItemRead, status_code=status.HTTP_201_CREATED)
def add_watchlist_item(payload: WatchlistItemCreate, db: Session = Depends(get_db)):
    ticker = payload.ticker.strip().upper()
    if not ticker.replace(".", "").replace("-", "").isalnum():
        raise HTTPException(status_code=400, detail="Ticker may only contain letters, numbers, dots, and dashes")
    item = WatchlistTicker(ticker=ticker, company_name=payload.company_name)
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"{ticker} is already on the watchlist") from exc
    db.refresh(item)
    return item


@app.delete(f"{settings.api_prefix}/watchlist/{{ticker}}", status_code=status.HTTP_204_NO_CONTENT)
def remove_watchlist_item(ticker: str, db: Session = Depends(get_db)):
    item = db.scalar(select(WatchlistTicker).where(WatchlistTicker.ticker == ticker.upper()))
    if item is None:
        raise HTTPException(status_code=404, detail="Ticker not found")
    db.delete(item)
    db.commit()


@app.post(f"{settings.api_prefix}/scan", response_model=ScanResponse)
def scan_now(db: Session = Depends(get_db)):
    signals = scanner.scan_watchlist(db)
    return ScanResponse(scanned=[signal.ticker for signal in signals], signals=signals)


@app.post(f"{settings.api_prefix}/scan/{{ticker}}", response_model=SignalRead)
def scan_single_ticker(ticker: str, db: Session = Depends(get_db)):
    item = db.scalar(select(WatchlistTicker).where(WatchlistTicker.ticker == ticker.upper()))
    if item is None:
        item = WatchlistTicker(ticker=ticker.upper())
        db.add(item)
        db.commit()
        db.refresh(item)
    signal = scanner.scan_ticker(db, item)
    db.commit()
    db.refresh(signal)
    return signal


@app.get(f"{settings.api_prefix}/signals", response_model=list[SignalRead])
def list_signals(db: Session = Depends(get_db)):
    return db.scalars(select(SignalScan).order_by(desc(SignalScan.trading_date), desc(SignalScan.suspicion_score))).all()
