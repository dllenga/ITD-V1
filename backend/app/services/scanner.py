from __future__ import annotations

import math
from statistics import mean, pstdev

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import SignalScan, WatchlistTicker
from app.services.market_data import MarketDataService
from app.services.news import NewsService
from app.services.sec_edgar import SecEdgarService


class SignalScanner:
    def __init__(self) -> None:
        self.market_data = MarketDataService()
        self.news = NewsService()
        self.sec = SecEdgarService()

    def scan_watchlist(self, db: Session) -> list[SignalScan]:
        tickers = db.scalars(select(WatchlistTicker).order_by(WatchlistTicker.ticker)).all()
        scans = [self.scan_ticker(db, item) for item in tickers]
        db.commit()
        return scans

    def latest_signals(self, db: Session) -> list[SignalScan]:
        return db.scalars(select(SignalScan).order_by(desc(SignalScan.trading_date), desc(SignalScan.suspicion_score))).all()

    def scan_ticker(self, db: Session, watchlist_item: WatchlistTicker) -> SignalScan:
        ticker = watchlist_item.ticker.upper()
        bars = self.market_data.get_daily_bars(ticker, days=45)
        if len(bars) < 31:
            raise ValueError(f"At least 31 daily bars are required to scan {ticker}")

        today = bars[-1]
        previous = bars[-2]
        prior_20 = bars[-21:-1]
        prior_30 = bars[-31:-1]
        avg_20 = mean(bar["volume"] for bar in prior_20)
        avg_30 = mean(bar["volume"] for bar in prior_30)
        volume_multiple = today["volume"] / avg_30 if avg_30 else 0
        volume_spike = volume_multiple > 3
        price_change_pct = ((today["close"] - previous["close"]) / previous["close"]) * 100 if previous["close"] else 0
        returns = [
            ((bars[idx]["close"] - bars[idx - 1]["close"]) / bars[idx - 1]["close"]) * 100
            for idx in range(len(bars) - 30, len(bars) - 1)
            if bars[idx - 1]["close"]
        ]
        volatility = pstdev(returns) if len(returns) > 1 else 0
        price_z_score = (price_change_pct - mean(returns)) / volatility if volatility else 0

        options = self.market_data.get_options_snapshot(ticker)
        options_volume = options.get("volume") if options else None
        open_interest = options.get("open_interest") if options else None
        normal_options_volume = options.get("normal_volume") if options else None
        options_multiple = (
            options_volume / normal_options_volume
            if options_volume is not None and normal_options_volume not in (None, 0)
            else None
        )
        options_signal = bool(
            options
            and (
                (options_multiple is not None and options_multiple > 5)
                or (open_interest is not None and options_volume is not None and options_volume > open_interest)
            )
        )

        filings = self.sec.get_recent_filings(ticker)
        headlines = self.news.get_recent_headlines(ticker)
        suspicion_score = self._score(volume_multiple, price_z_score, options_signal, filings, headlines)
        explanation = self._explain(ticker, volume_multiple, price_z_score, options_signal, filings, headlines, suspicion_score)

        existing = db.scalar(
            select(SignalScan).where(SignalScan.ticker == ticker, SignalScan.trading_date == today["date"])
        )
        scan = existing or SignalScan(watchlist_ticker_id=watchlist_item.id, ticker=ticker, trading_date=today["date"])
        scan.watchlist_ticker_id = watchlist_item.id
        scan.close_price = round(float(today["close"]), 2)
        scan.previous_close = round(float(previous["close"]), 2)
        scan.price_change_pct = round(price_change_pct, 2)
        scan.price_move_z_score = round(price_z_score, 2)
        scan.volume = int(today["volume"])
        scan.avg_volume_20d = round(avg_20, 2)
        scan.avg_volume_30d = round(avg_30, 2)
        scan.volume_multiple_30d = round(volume_multiple, 2)
        scan.volume_spike = volume_spike
        scan.options_volume = int(options_volume) if options_volume is not None else None
        scan.options_open_interest = int(open_interest) if open_interest is not None else None
        scan.options_volume_multiple = round(options_multiple, 2) if options_multiple is not None else None
        scan.options_signal = options_signal
        scan.suspicion_score = suspicion_score
        scan.explanation = explanation
        scan.news = headlines
        scan.filings = filings
        db.add(scan)
        db.flush()
        db.refresh(scan)
        return scan

    def _score(
        self,
        volume_multiple: float,
        price_z_score: float,
        options_signal: bool,
        filings: list[dict],
        headlines: list[dict],
    ) -> int:
        score = 0
        score += min(max((volume_multiple - 1) * 12, 0), 40)
        score += min(abs(price_z_score) * 10, 25)
        if options_signal:
            score += 20
        if any(filing.get("form_type") == "8-K" for filing in filings):
            score += 8
        if any(filing.get("form_type") == "4" for filing in filings):
            score += 5
        if headlines:
            score += 7
        return int(min(round(score), 100))

    def _explain(
        self,
        ticker: str,
        volume_multiple: float,
        price_z_score: float,
        options_signal: bool,
        filings: list[dict],
        headlines: list[dict],
        score: int,
    ) -> str:
        reasons = [f"{ticker} received a suspicion score of {score}/100 based on anomaly indicators."]
        if volume_multiple > 3:
            reasons.append(f"Share volume was {volume_multiple:.1f}x the recent 30-day average, crossing the spike threshold.")
        else:
            reasons.append(f"Share volume was {volume_multiple:.1f}x the 30-day average, below the spike threshold.")
        if abs(price_z_score) >= 2:
            reasons.append(f"The price move was {price_z_score:.1f} standard deviations from recent volatility.")
        if options_signal:
            reasons.append("Options activity was unusual versus normal volume or open interest.")
        if filings:
            forms = ", ".join(sorted({filing.get("form_type", "filing") for filing in filings}))
            reasons.append(f"Recent SEC filings were found: {forms}.")
        if headlines:
            reasons.append("Recent company headlines were also present and should be reviewed for context.")
        reasons.append("This is an anomaly flag only and does not prove insider trading or illegal conduct.")
        return " ".join(reasons)
