from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from app.config import settings


class SecEdgarService:
    def __init__(self) -> None:
        self._client = httpx.Client(
            timeout=20,
            headers={"User-Agent": settings.sec_user_agent, "Accept-Encoding": "gzip, deflate"},
        )

    def get_recent_filings(self, ticker: str, limit: int = 5) -> list[dict[str, Any]]:
        if not settings.sec_user_agent:
            return []
        try:
            cik = self._lookup_cik(ticker)
            if not cik:
                return self._demo_filings(ticker) if settings.allow_demo_data else []
            padded_cik = str(cik).zfill(10)
            response = self._client.get(f"https://data.sec.gov/submissions/CIK{padded_cik}.json")
            response.raise_for_status()
            recent = response.json().get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            accession_numbers = recent.get("accessionNumber", [])
            filing_dates = recent.get("filingDate", [])
            primary_docs = recent.get("primaryDocument", [])
            filings = []
            for idx, form_type in enumerate(forms):
                if form_type not in {"4", "8-K"}:
                    continue
                accession = accession_numbers[idx].replace("-", "")
                url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}/{primary_docs[idx]}"
                filed_at = None
                if idx < len(filing_dates):
                    filed_at = datetime.fromisoformat(filing_dates[idx]).replace(tzinfo=timezone.utc).isoformat()
                filings.append({"form_type": form_type, "filed_at": filed_at, "title": f"SEC Form {form_type}", "url": url})
                if len(filings) >= limit:
                    break
            return filings
        except httpx.HTTPError:
            return self._demo_filings(ticker) if settings.allow_demo_data else []

    def _lookup_cik(self, ticker: str) -> str | None:
        response = self._client.get("https://www.sec.gov/files/company_tickers.json")
        response.raise_for_status()
        symbol = ticker.upper()
        for entry in response.json().values():
            if entry.get("ticker", "").upper() == symbol:
                return str(entry.get("cik_str"))
        return None

    def _demo_filings(self, ticker: str) -> list[dict[str, Any]]:
        return [
            {
                "form_type": "8-K",
                "filed_at": datetime.now(timezone.utc).isoformat(),
                "title": f"Demo Form 8-K filing for {ticker.upper()}",
                "url": None,
            }
        ]
