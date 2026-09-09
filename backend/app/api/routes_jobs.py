from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.schemas import JobOut
from app.db.database import get_db
from app.db.models import Job

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _to_job_out(job: Job) -> JobOut:
    return JobOut(
        id=job.id, title=job.title, company=job.company, location=job.location,
        remote=job.remote, role_category=job.role_category, source=job.source, url=job.url,
        salary_min=job.salary_min, salary_max=job.salary_max, posted_at=job.posted_at,
        skills=[s.skill for s in job.skills],
    )


@router.get("", response_model=list[JobOut])
def list_jobs(
    q: Optional[str] = Query(None, description="free-text search over title/company"),
    role_category: Optional[str] = None,
    remote_only: bool = False,
    skill: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(Job)
    if q:
        like = f"%{q}%"
        query = query.filter((Job.title.ilike(like)) | (Job.company.ilike(like)))
    if role_category:
        query = query.filter(Job.role_category == role_category)
    if remote_only:
        query = query.filter(Job.remote.is_(True))
    if skill:
        query = query.join(Job.skills).filter(Job.skills.any(skill=skill))

    jobs = query.order_by(Job.scraped_at.desc()).offset(offset).limit(limit).all()
    return [_to_job_out(j) for j in jobs]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).get(job_id)
    if not job:
        from fastapi import HTTPException
        raise HTTPException(404, "job not found")
    return _to_job_out(job)
