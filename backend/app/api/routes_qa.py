from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import MarketQARequest, MarketQAResponse
from app.db.database import get_db
from app.db.models import Job
from app.ml.market_qa import MarketQA

router = APIRouter(prefix="/api/qa", tags=["qa"])
_qa = MarketQA()


@router.post("", response_model=MarketQAResponse)
def ask_market(req: MarketQARequest, db: Session = Depends(get_db)):
    jobs = db.query(Job).order_by(Job.scraped_at.desc()).limit(300).all()
    job_dicts = [
        {"id": j.id, "title": j.title, "company": j.company, "description": j.description or "",
         "url": j.url, "skills": [s.skill for s in j.skills]}
        for j in jobs
    ]
    result = _qa.ask(req.question, job_dicts, top_k=req.top_k)
    return MarketQAResponse(answer=result.answer, mode=result.mode, sources=result.sources)
