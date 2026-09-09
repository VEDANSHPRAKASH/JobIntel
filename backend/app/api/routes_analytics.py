from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.schemas import OverviewStats, RoleDistributionItem, SkillTrendItem
from app.db.database import get_db
from app.db.models import Job, JobSkill

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview", response_model=OverviewStats)
def overview(db: Session = Depends(get_db)):
    total_jobs = db.query(func.count(Job.id)).scalar() or 0
    total_companies = db.query(func.count(func.distinct(Job.company))).scalar() or 0
    remote_jobs = db.query(func.count(Job.id)).filter(Job.remote.is_(True)).scalar() or 0
    remote_pct = round((remote_jobs / total_jobs) * 100, 1) if total_jobs else 0.0

    source_rows = db.query(Job.source, func.count(Job.id)).group_by(Job.source).all()
    last_ingested = db.query(func.max(Job.scraped_at)).scalar()

    return OverviewStats(
        total_jobs=total_jobs,
        total_companies=total_companies,
        remote_pct=remote_pct,
        sources={s: c for s, c in source_rows},
        last_ingested_at=last_ingested,
    )


@router.get("/skills-trend", response_model=list[SkillTrendItem])
def skills_trend(limit: int = 20, db: Session = Depends(get_db)):
    rows = (
        db.query(JobSkill.skill, func.count(func.distinct(JobSkill.job_id)).label("cnt"))
        .group_by(JobSkill.skill)
        .order_by(func.count(func.distinct(JobSkill.job_id)).desc())
        .limit(limit)
        .all()
    )
    return [SkillTrendItem(skill=s, job_count=c) for s, c in rows]


@router.get("/roles", response_model=list[RoleDistributionItem])
def role_distribution(db: Session = Depends(get_db)):
    rows = (
        db.query(Job.role_category, func.count(Job.id))
        .group_by(Job.role_category)
        .order_by(func.count(Job.id).desc())
        .all()
    )
    return [RoleDistributionItem(role_category=r or "Other", job_count=c) for r, c in rows]
