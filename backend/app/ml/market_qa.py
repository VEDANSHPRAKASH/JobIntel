
import os
from dataclasses import dataclass

from app.ml import embeddings
from app.ml.vector_store import VectorIndex


@dataclass
class QAResult:
    answer: str
    sources: list[dict]   # [{title, company, url}]
    mode: str              # 'llm' | 'extractive'


SYSTEM_PROMPT = (
    "You are a job-market analyst. Answer the user's question using ONLY the "
    "job postings provided as context. Cite company names inline when relevant. "
    "If the context doesn't contain enough information, say so plainly."
)


class MarketQA:
    def build_index(self, jobs: list[dict]) -> tuple[VectorIndex, list[dict]]:
        texts = [f"{j['title']} at {j['company']}: {j['description'][:800]}" for j in jobs]
        embeddings.fit_tfidf_if_needed(texts)
        vecs = embeddings.encode(texts)
        index = VectorIndex(dim=vecs.shape[1])
        index.build(vecs)
        return index, jobs

    def ask(self, question: str, jobs: list[dict], top_k: int = 6) -> QAResult:
        if not jobs:
            return QAResult(answer="No job data available yet — run an ingestion first.", sources=[], mode="extractive")

        texts = [f"{j['title']} at {j['company']}: {j['description'][:800]}" for j in jobs]
        embeddings.fit_tfidf_if_needed(texts + [question])  # fit once on the combined corpus (no-op if already fit)

        index, job_list = self.build_index(jobs)
        q_vec = embeddings.encode([question])[0]
        hits = index.search(q_vec, top_k=top_k)
        retrieved = [job_list[h.index] for h in hits]
        sources = [{"title": j["title"], "company": j["company"], "url": j.get("url", "")} for j in retrieved]

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key:
            answer = self._llm_answer(question, retrieved, api_key)
            return QAResult(answer=answer, sources=sources, mode="llm")

        return QAResult(answer=self._extractive_answer(question, retrieved), sources=sources, mode="extractive")

    def _llm_answer(self, question: str, retrieved: list[dict], api_key: str) -> str:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        context = "\n\n".join(
            f"[{j['title']} @ {j['company']}]\n{j['description'][:600]}" for j in retrieved
        )
        resp = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}],
        )
        return "".join(b.text for b in resp.content if b.type == "text")

    def _extractive_answer(self, question: str, retrieved: list[dict]) -> str:
        from collections import Counter
        skill_counts = Counter()
        for j in retrieved:
            skill_counts.update(s.lower() for s in j.get("skills", []))
        top_skills = [s for s, _ in skill_counts.most_common(8)]
        lines = [f"Based on {len(retrieved)} matching postings, the most common requirements are: "
                  + (", ".join(top_skills) if top_skills else "not enough tagged skill data yet") + "."]
        for j in retrieved[:3]:
            lines.append(f"- {j['title']} at {j['company']}: {j['description'][:160].strip()}...")
        lines.append("(Set ANTHROPIC_API_KEY for a synthesized natural-language answer instead of this extractive summary.)")
        return "\n".join(lines)
