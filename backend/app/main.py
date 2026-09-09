import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_analytics, routes_ingest, routes_jobs, routes_match, routes_qa
from app.core.config import settings
from app.core.scheduler import start_scheduler
from app.db.database import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(title=settings.APP_NAME, version=settings.VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_jobs.router)
app.include_router(routes_analytics.router)
app.include_router(routes_ingest.router)
app.include_router(routes_match.router)
app.include_router(routes_qa.router)


@app.on_event("startup")
def on_startup():
    init_db()
    start_scheduler()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": settings.APP_NAME, "version": settings.VERSION}
