from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.config import settings


class NewsService:
    def __init__(self) -> None:
        self._client = httpx.Client(timeout=20)

    def get_recent_headlines(self, ticker: str, limit: int = 5) -> list[dict[str, Any]]:
        if settings.news_api_key:
            response = self._client.get(
                f"{settings.news_api_base_url}/everything",
                params={
                    "q": ticker.upper(),
                    "sortBy": "publishedAt",
                    "language": "en",
                    "pageSize": limit,
                    "apiKey": settings.news_api_key,
                },
            )
            response.raise_for_status()
            articles = response.json().get("articles", [])
            return [
                {
                    "headline": article.get("title"),
                    "source": (article.get("source") or {}).get("name"),
                    "published_at": article.get("publishedAt"),
                    "url": article.get("url"),
                }
                for article in articles[:limit]
            ]

        if not settings.allow_demo_data:
            return []
        now = datetime.now(timezone.utc)
        return [
            {
                "headline": f"{ticker.upper()} draws market attention ahead of expected company update",
                "source": "Demo News",
                "published_at": (now - timedelta(hours=3)).isoformat(),
                "url": None,
            }
        ]
