
from dataclasses import dataclass

from app.ml import embeddings
from app.ml.skill_extractor import SkillExtractor
from app.ml.vector_store import VectorIndex


@dataclass
class MatchResult:
    job_id: int
    title: str
    company: str
    score: float
    matched_skills: list[str]
    missing_skills: list[str]


class ResumeMatcher:
    def __init__(self, extractor: SkillExtractor | None = None):
        self.extractor = extractor or SkillExtractor()

    def match(self, resume_text: str, jobs: list[dict], top_k: int = 10) -> list[MatchResult]:
        
        if not jobs:
            return []

        job_texts = [f"{j['title']}\n{j['description']}" for j in jobs]
        embeddings.fit_tfidf_if_needed(job_texts + [resume_text])

        job_vecs = embeddings.encode(job_texts)
        resume_vec = embeddings.encode([resume_text])[0]

        index = VectorIndex(dim=job_vecs.shape[1])
        index.build(job_vecs)
        hits = index.search(resume_vec, top_k=top_k)

        resume_skills = {s.name.lower() for s in self.extractor.extract("", resume_text, [])}

        results = []
        for hit in hits:
            job = jobs[hit.index]
            job_skills = {s.lower() for s in job.get("skills", [])}
            results.append(MatchResult(
                job_id=job["id"],
                title=job["title"],
                company=job["company"],
                score=round(float(hit.score), 4),
                matched_skills=sorted(job_skills & resume_skills),
                missing_skills=sorted(job_skills - resume_skills),
            ))
        return results
