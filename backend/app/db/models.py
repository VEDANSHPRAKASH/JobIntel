
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, Boolean, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import relationship

from app.db.database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String, nullable=False, index=True)
    source = Column(String, nullable=False, index=True)       # 'remoteok' | 'arbeitnow'
    title = Column(String, nullable=False)
    company = Column(String, index=True)
    location = Column(String)
    remote = Column(Boolean, default=False)
    role_category = Column(String, index=True)                # predicted by role_classifier
    description = Column(Text)
    url = Column(String)
    salary_min = Column(Float, nullable=True)
    salary_max = Column(Float, nullable=True)
    posted_at = Column(DateTime, nullable=True)
    scraped_at = Column(DateTime, default=datetime.utcnow)
    embedding_id = Column(Integer, nullable=True)              # row index inside the FAISS index

    skills = relationship("JobSkill", back_populates="job", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_source_external_id"),)


class JobSkill(Base):
    __tablename__ = "job_skills"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    skill = Column(String, nullable=False, index=True)
    method = Column(String, default="regex")   # 'source_tag' | 'regex' | 'semantic'
    confidence = Column(Float, default=1.0)

    job = relationship("Job", back_populates="skills")


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String, nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    status = Column(String, default="running")   # running | success | failed | partial
    jobs_fetched = Column(Integer, default=0)
    jobs_new = Column(Integer, default=0)
    jobs_skipped = Column(Integer, default=0)
    error = Column(Text, nullable=True)
    cursor = Column(String, nullable=True)        # last processed page/offset, for resume
