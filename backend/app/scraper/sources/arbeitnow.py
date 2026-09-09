import logging
from datetime import datetime
from typing import AsyncIterator, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.scraper.base_source import BaseSource, RawJob
from app.scraper.rate_limiter import AdaptiveRateLimiter

logger = logging.getLogger("jobintel.sources.arbeitnow")

API_URL = "https://www.arbeitnow.com/api/job-board-api"
HEADERS = {"User-Agent": "JobIntel-Portfolio-Project/1.0 (+educational use)"}


class ArbeitnowSource(BaseSource):
    name = "arbeitnow"

    def __init__(self, limiter: Optional[AdaptiveRateLimiter] = None, max_pages: int = 5,
                 http_client: Optional[httpx.AsyncClient] = None):
        self.limiter = limiter or AdaptiveRateLimiter()
        self.max_pages = max_pages
        self._client = http_client
        self._last_cursor = "1"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def _get_page(self, client: httpx.AsyncClient, page: int):
        resp = await client.get(API_URL, headers=HEADERS, params={"page": page}, timeout=15)
        resp.raise_for_status()
        return resp.json()

    async def fetch(self, cursor: Optional[str] = None) -> AsyncIterator[RawJob]:
        start_page = int(cursor) if cursor else 1
        owns_client = self._client is None
        client = self._client or httpx.AsyncClient()
        try:
            for page in range(start_page, start_page + self.max_pages):
                try:
                    async with self.limiter:
                        payload = await self._get_page(client, page)
                    self.limiter.report(success=True)
                except Exception:
                    self.limiter.report(success=False)
                    logger.exception("Arbeitnow fetch failed on page %d", page)
                    break

                rows = payload.get("data", [])
                if not rows:
                    break

                for row in rows:
                    posted_at = None
                    if row.get("created_at"):
                        try:
                            posted_at = datetime.fromtimestamp(int(row["created_at"]))
                        except (ValueError, TypeError):
                            posted_at = None

                    yield RawJob(
                        external_id=str(row.get("slug") or row.get("url") or row["title"]),
                        source=self.name,
                        title=row.get("title", "").strip(),
                        company=row.get("company_name", "").strip(),
                        location=row.get("location", "").strip() or "Not specified",
                        remote=bool(row.get("remote", False)),
                        description=row.get("description", "") or "",
                        url=row.get("url", ""),
                        tags=[t.strip() for t in (row.get("tags") or []) if t],
                        posted_at=posted_at,
                    )
                self._last_cursor = str(page + 1)
        finally:
            if owns_client:
                await client.aclose()

    def get_cursor(self) -> str:
        return self._last_cursor
