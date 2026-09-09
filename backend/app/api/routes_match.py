from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import ResumeMatchItem, ResumeMatchRequest
from app.db.database import get_db
from app.db.models import Job
from app.ml.resume_matcher import ResumeMatcher

router = APIRouter(prefix="/api/match", tags=["match"])
_matcher = ResumeMatcher()


@router.post("/resume", response_model=list[ResumeMatchItem])
def match_resume(req: ResumeMatchRequest, db: Session = Depends(get_db)):
    jobs = db.query(Job).order_by(Job.scraped_at.desc()).limit(500).all()
    job_dicts = [
        {"id": j.id, "title": j.title, "company": j.company, "description": j.description,
         "skills": [s.skill for s in j.skills]}
        for j in jobs
    ]
    results = _matcher.match(req.resume_text, job_dicts, top_k=req.top_k)
    return [ResumeMatchItem(**r.__dict__) for r in results]
