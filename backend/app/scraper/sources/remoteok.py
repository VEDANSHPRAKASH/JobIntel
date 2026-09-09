import logging
from datetime import datetime
from typing import AsyncIterator, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.scraper.base_source import BaseSource, RawJob
from app.scraper.rate_limiter import AdaptiveRateLimiter

logger = logging.getLogger("jobintel.sources.remoteok")

API_URL = "https://remoteok.com/api"
HEADERS = {"User-Agent": "JobIntel-Portfolio-Project/1.0 (+educational use)"}


class RemoteOKSource(BaseSource):
    name = "remoteok"

    def __init__(self, limiter: Optional[AdaptiveRateLimiter] = None, http_client: Optional[httpx.AsyncClient] = None):
        self.limiter = limiter or AdaptiveRateLimiter()
        self._client = http_client

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def _get(self, client: httpx.AsyncClient):
        resp = await client.get(API_URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        return resp.json()

    async def fetch(self, cursor: Optional[str] = None) -> AsyncIterator[RawJob]:
        # RemoteOK returns the whole feed in one shot (no pagination), so
        # `cursor` here just means "skip the first N we've already seen" —
        # useful when resuming a run that died partway through processing.
        start_index = int(cursor) if cursor else 0

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient()
        try:
            async with self.limiter:
                data = await self._get(client)
            self.limiter.report(success=True)
        except Exception:
            self.limiter.report(success=False)
            logger.exception("RemoteOK fetch failed")
            raise
        finally:
            if owns_client:
                await client.aclose()

        rows = [r for r in data if isinstance(r, dict) and r.get("id")]
        for idx, row in enumerate(rows[start_index:], start=start_index):
            posted_at = None
            if row.get("date"):
                try:
                    posted_at = datetime.fromisoformat(row["date"].replace("Z", "+00:00"))
                except ValueError:
                    posted_at = None

            salary_min = _to_float(row.get("salary_min"))
            salary_max = _to_float(row.get("salary_max"))

            yield RawJob(
                external_id=str(row["id"]),
                source=self.name,
                title=row.get("position", "").strip(),
                company=row.get("company", "").strip(),
                location=row.get("location", "").strip() or "Remote",
                remote=True,
                description=row.get("description", "") or "",
                url=row.get("url", f"https://remoteok.com/remote-jobs/{row['id']}"),
                tags=[t.strip() for t in (row.get("tags") or []) if t and isinstance(t, str)],
                salary_min=salary_min,
                salary_max=salary_max,
                posted_at=posted_at,
            )
            # cursor advances after each yielded record so a crash mid-batch
            # can resume from exactly this index next run
            self._last_cursor = idx + 1

    def get_cursor(self) -> str:
        return str(getattr(self, "_last_cursor", 0))


def _to_float(val) -> Optional[float]:
    try:
        return float(val) if val not in (None, "", 0, "0") else None
    except (TypeError, ValueError):
        return None
