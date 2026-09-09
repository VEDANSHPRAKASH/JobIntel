import logging

from sqlalchemy.orm import Session

from app.db.models import Job, JobSkill
from app.ml.role_classifier import RoleClassifier
from app.ml.skill_extractor import SkillExtractor
from app.scraper import checkpoint
from app.scraper.base_source import BaseSource

logger = logging.getLogger("jobintel.orchestrator")

_extractor = SkillExtractor()
_role_clf = RoleClassifier()


async def ingest_source(db: Session, source: BaseSource, resume: bool = True) -> dict:
    cursor = checkpoint.last_successful_cursor(db, source.name) if resume else None
    run = checkpoint.start_run(db, source.name)

    fetched = new_count = skipped = 0
    try:
        async for raw in source.fetch(cursor=cursor):
            fetched += 1
            exists = (
                db.query(Job)
                .filter(Job.source == raw.source, Job.external_id == raw.external_id)
                .first()
            )
            if exists:
                skipped += 1
                continue

            skills = _extractor.extract(raw.title, raw.description, raw.tags)
            role = _role_clf.predict(raw.title, raw.description)

            job = Job(
                external_id=raw.external_id,
                source=raw.source,
                title=raw.title,
                company=raw.company,
                location=raw.location,
                remote=raw.remote,
                role_category=role,
                description=raw.description,
                url=raw.url,
                salary_min=raw.salary_min,
                salary_max=raw.salary_max,
                posted_at=raw.posted_at,
            )
            job.skills = [
                JobSkill(skill=s.name, method=s.method, confidence=s.confidence) for s in skills
            ]
            db.add(job)
            new_count += 1

            if fetched % 25 == 0:
                db.commit()
                live_cursor = getattr(source, "get_cursor", lambda: None)()
                checkpoint.update_cursor(db, run, live_cursor or "", fetched, new_count, skipped)

        db.commit()
        final_cursor = getattr(source, "get_cursor", lambda: None)()
        checkpoint.update_cursor(db, run, final_cursor or "", fetched, new_count, skipped)
        checkpoint.finish_run(db, run, status="success")
        logger.info("Ingested %s: %d fetched, %d new, %d skipped", source.name, fetched, new_count, skipped)

    except Exception as exc:
        db.rollback()
        checkpoint.finish_run(db, run, status="partial" if new_count else "failed", error=str(exc))
        logger.exception("Ingestion of %s failed after %d new jobs", source.name, new_count)
        raise

    return {"source": source.name, "fetched": fetched, "new": new_count, "skipped": skipped, "status": run.status}
