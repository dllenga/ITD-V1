from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


DISCLAIMER = "This tool identifies unusual market activity. It does not prove insider trading or illegal conduct."


class WatchlistItemCreate(BaseModel):
    ticker: str = Field(..., min_length=1, max_length=16, examples=["AAPL"])
    company_name: str | None = None


class WatchlistItemRead(BaseModel):
    id: int
    ticker: str
    company_name: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SignalRead(BaseModel):
    id: int
    ticker: str
    trading_date: date
    close_price: float
    previous_close: float | None
    price_change_pct: float
    price_move_z_score: float
    volume: int
    avg_volume_20d: float
    avg_volume_30d: float
    volume_multiple_30d: float
    volume_spike: bool
    options_volume: int | None
    options_open_interest: int | None
    options_volume_multiple: float | None
    options_signal: bool
    suspicion_score: int
    explanation: str
    news: list[dict[str, Any]]
    filings: list[dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class ScanResponse(BaseModel):
    disclaimer: str = DISCLAIMER
    scanned: list[str]
    signals: list[SignalRead]
