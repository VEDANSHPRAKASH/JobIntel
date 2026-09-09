from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import IngestionRun


def start_run(db: Session, source: str) -> IngestionRun:
    run = IngestionRun(source=source, status="running")
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def update_cursor(db: Session, run: IngestionRun, cursor: str, fetched: int, new: int, skipped: int) -> None:
    run.cursor = cursor
    run.jobs_fetched = fetched
    run.jobs_new = new
    run.jobs_skipped = skipped
    db.commit()


def finish_run(db: Session, run: IngestionRun, status: str, error: str | None = None) -> None:
    run.status = status
    run.error = error
    run.finished_at = datetime.utcnow()
    db.commit()


def last_successful_cursor(db: Session, source: str) -> str | None:
    run = (
        db.query(IngestionRun)
        .filter(IngestionRun.source == source, IngestionRun.status == "success")
        .order_by(IngestionRun.finished_at.desc())
        .first()
    )
    return run.cursor if run else None
