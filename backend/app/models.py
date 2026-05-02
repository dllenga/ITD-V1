from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class WatchlistTicker(Base):
    __tablename__ = "watchlist_tickers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    ticker: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    scans: Mapped[list["SignalScan"]] = relationship(
        back_populates="watchlist_ticker", cascade="all, delete-orphan"
    )


class SignalScan(Base):
    __tablename__ = "signal_scans"
    __table_args__ = (UniqueConstraint("ticker", "trading_date", name="uq_signal_scan_ticker_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    watchlist_ticker_id: Mapped[int] = mapped_column(ForeignKey("watchlist_tickers.id", ondelete="CASCADE"))
    ticker: Mapped[str] = mapped_column(String(16), index=True)
    trading_date: Mapped[date] = mapped_column(Date, index=True)
    close_price: Mapped[float] = mapped_column(Float)
    previous_close: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_change_pct: Mapped[float] = mapped_column(Float)
    price_move_z_score: Mapped[float] = mapped_column(Float)
    volume: Mapped[int] = mapped_column(Integer)
    avg_volume_20d: Mapped[float] = mapped_column(Float)
    avg_volume_30d: Mapped[float] = mapped_column(Float)
    volume_multiple_30d: Mapped[float] = mapped_column(Float)
    volume_spike: Mapped[bool] = mapped_column(Boolean, default=False)
    options_volume: Mapped[int | None] = mapped_column(Integer, nullable=True)
    options_open_interest: Mapped[int | None] = mapped_column(Integer, nullable=True)
    options_volume_multiple: Mapped[float | None] = mapped_column(Float, nullable=True)
    options_signal: Mapped[bool] = mapped_column(Boolean, default=False)
    suspicion_score: Mapped[int] = mapped_column(Integer)
    explanation: Mapped[str] = mapped_column(Text)
    news: Mapped[list[dict]] = mapped_column(JSON, default=list)
    filings: Mapped[list[dict]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    watchlist_ticker: Mapped[WatchlistTicker] = relationship(back_populates="scans")
