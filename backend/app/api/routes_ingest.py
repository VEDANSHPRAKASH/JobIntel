from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import IngestResponse
from app.db.database import get_db
from app.scraper.orchestrator import ingest_source
from app.scraper.sources.arbeitnow import ArbeitnowSource
from app.scraper.sources.remoteok import RemoteOKSource

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

SOURCES = {
    "remoteok": RemoteOKSource,
    "arbeitnow": ArbeitnowSource,
}


@router.post("/run", response_model=IngestResponse)
async def run_ingestion(source: str | None = None, db: Session = Depends(get_db)):
    
    targets = [source] if source else list(SOURCES.keys())
    results = []
    for name in targets:
        if name not in SOURCES:
            results.append({"source": name, "error": "unknown source"})
            continue
        adapter = SOURCES[name]()
        result = await ingest_source(db, adapter)
        results.append(result)
    return IngestResponse(results=results)
