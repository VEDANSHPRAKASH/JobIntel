
import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.config import settings
from app.db.database import session_scope
from app.scraper.orchestrator import ingest_source
from app.scraper.sources.arbeitnow import ArbeitnowSource
from app.scraper.sources.remoteok import RemoteOKSource

logger = logging.getLogger("jobintel.scheduler")
_scheduler = AsyncIOScheduler()


async def _run_all_sources():
    for adapter_cls in (RemoteOKSource, ArbeitnowSource):
        adapter = adapter_cls()
        with session_scope() as db:
            try:
                await ingest_source(db, adapter)
            except Exception:
                logger.exception("Scheduled ingestion failed for %s", adapter.name)


def start_scheduler():
    if not settings.ENABLE_SCHEDULER:
        logger.info("Scheduler disabled (JOBINTEL_ENABLE_SCHEDULER=false)")
        return
    _scheduler.add_job(
        lambda: asyncio.create_task(_run_all_sources()),
        "interval",
        hours=settings.AUTO_INGEST_HOURS,
        id="periodic_ingest",
        next_run_time=None,  # first run waits one full interval; call /api/ingest/run for an immediate one
    )
    _scheduler.start()
    logger.info("Scheduler started: ingest every %d hours", settings.AUTO_INGEST_HOURS)
