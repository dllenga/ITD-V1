from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from typing import Any

import httpx

from app.config import settings


class MarketDataService:
    """Fetches market data and falls back to deterministic demo data."""

    def __init__(self) -> None:
        self._client = httpx.Client(timeout=20)

    def get_daily_bars(self, ticker: str, days: int = 45) -> list[dict[str, Any]]:
        if settings.polygon_api_key:
            end = date.today()
            start = end - timedelta(days=days * 2)
            url = (
                f"{settings.polygon_base_url}/v2/aggs/ticker/{ticker.upper()}/range/1/day/"
                f"{start.isoformat()}/{end.isoformat()}"
            )
            response = self._client.get(
                url,
                params={"adjusted": "true", "sort": "asc", "limit": 120, "apiKey": settings.polygon_api_key},
            )
            response.raise_for_status()
            bars = response.json().get("results", [])
            return [
                {
                    "date": datetime.fromtimestamp(bar["t"] / 1000).date(),
                    "open": float(bar["o"]),
                    "close": float(bar["c"]),
                    "volume": int(bar["v"]),
                }
                for bar in bars[-days:]
            ]

        if not settings.allow_demo_data:
            raise RuntimeError("POLYGON_API_KEY is required when ALLOW_DEMO_DATA is false")
        return self._demo_daily_bars(ticker, days)

    def get_options_snapshot(self, ticker: str) -> dict[str, Any] | None:
        if settings.polygon_api_key:
            url = f"{settings.polygon_base_url}/v3/snapshot/options/{ticker.upper()}"
            response = self._client.get(url, params={"limit": 250, "apiKey": settings.polygon_api_key})
            if response.status_code == 404:
                return None
            response.raise_for_status()
            results = response.json().get("results", [])
            total_volume = 0
            total_open_interest = 0
            for contract in results:
                day = contract.get("day") or {}
                details = contract.get("details") or {}
                total_volume += int(day.get("volume") or 0)
                total_open_interest += int(details.get("open_interest") or 0)
            normal_volume = max(total_open_interest / 20, 1) if total_open_interest else 0
            return {"volume": total_volume, "open_interest": total_open_interest, "normal_volume": normal_volume}

        if not settings.allow_demo_data:
            return None
        return self._demo_options_snapshot(ticker)

    def _demo_daily_bars(self, ticker: str, days: int) -> list[dict[str, Any]]:
        seed = sum(ord(char) for char in ticker.upper())
        base_price = 80 + (seed % 90)
        base_volume = 900_000 + (seed % 40) * 60_000
        bars: list[dict[str, Any]] = []
        start = date.today() - timedelta(days=days)
        for idx in range(days):
            trend = idx * 0.12
            cycle = math.sin((idx + seed) / 4) * 2.1
            close = base_price + trend + cycle
            open_price = close - math.sin((idx + seed) / 3)
            volume = int(base_volume * (1 + 0.12 * math.sin((idx + seed) / 5)))
            bars.append({"date": start + timedelta(days=idx + 1), "open": round(open_price, 2), "close": round(close, 2), "volume": volume})

        if seed % 3 == 0 and bars:
            bars[-1]["volume"] = int(base_volume * 4.2)
            bars[-1]["close"] = round(float(bars[-2]["close"]) * 1.07, 2)
        return bars

    def _demo_options_snapshot(self, ticker: str) -> dict[str, Any]:
        seed = sum(ord(char) for char in ticker.upper())
        normal_volume = 1_000 + (seed % 30) * 100
        volume = normal_volume * (6 if seed % 4 == 0 else 2)
        open_interest = normal_volume * (4 if seed % 5 else 1)
        return {"volume": int(volume), "open_interest": int(open_interest), "normal_volume": int(normal_volume)}
