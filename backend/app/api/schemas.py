from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class JobOut(BaseModel):
    id: int
    title: str
    company: str
    location: str
    remote: bool
    role_category: Optional[str]
    source: str
    url: str
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    posted_at: Optional[datetime] = None
    skills: list[str] = []

    class Config:
        from_attributes = True


class IngestResponse(BaseModel):
    results: list[dict]


class SkillTrendItem(BaseModel):
    skill: str
    job_count: int


class RoleDistributionItem(BaseModel):
    role_category: str
    job_count: int


class OverviewStats(BaseModel):
    total_jobs: int
    total_companies: int
    remote_pct: float
    sources: dict[str, int]
    last_ingested_at: Optional[datetime]


class ResumeMatchRequest(BaseModel):
    resume_text: str
    top_k: int = 10


class ResumeMatchItem(BaseModel):
    job_id: int
    title: str
    company: str
    score: float
    matched_skills: list[str]
    missing_skills: list[str]


class MarketQARequest(BaseModel):
    question: str
    top_k: int = 6


class MarketQAResponse(BaseModel):
    answer: str
    mode: str
    sources: list[dict]
