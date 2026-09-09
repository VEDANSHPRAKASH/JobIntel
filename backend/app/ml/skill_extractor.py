
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from app.ml import embeddings

logger = logging.getLogger("jobintel.ml.skill_extractor")

_TAXONOMY_PATH = Path(__file__).parent / "skills_taxonomy.json"


@dataclass
class ExtractedSkill:
    name: str
    method: str          # 'source_tag' | 'regex' | 'semantic'
    confidence: float


class SkillExtractor:
    def __init__(self, taxonomy_path: Path = _TAXONOMY_PATH,
                 semantic_threshold: float = 0.55, semantic_trigger_count: int = 3):
        with open(taxonomy_path, "r", encoding="utf-8") as f:
            self.taxonomy = json.load(f)["skills"]
        self._compiled = [
            (skill["name"], [re.compile(p, re.IGNORECASE) for p in skill["patterns"]])
            for skill in self.taxonomy
        ]
        self.semantic_threshold = semantic_threshold
        self.semantic_trigger_count = semantic_trigger_count
        self._skill_name_embeddings = None  # lazily built on first semantic call

    # -- Layer 1 -----------------------------------------------------
    @staticmethod
    def from_source_tags(tags: list[str]) -> list[ExtractedSkill]:
        seen, out = set(), []
        for tag in tags:
            norm = tag.strip()
            if norm and norm.lower() not in seen:
                seen.add(norm.lower())
                out.append(ExtractedSkill(name=norm, method="source_tag", confidence=1.0))
        return out

    # -- Layer 2 -----------------------------------------------------
    def from_regex(self, text: str) -> list[ExtractedSkill]:
        out = []
        for name, patterns in self._compiled:
            if any(p.search(text) for p in patterns):
                out.append(ExtractedSkill(name=name, method="regex", confidence=0.9))
        return out

    # -- Layer 3 -----------------------------------------------------
    def _ensure_skill_embeddings(self):
        if self._skill_name_embeddings is None:
            names = [s["name"] for s in self.taxonomy]
            embeddings.fit_tfidf_if_needed(names)
            self._skill_name_embeddings = (names, embeddings.encode(names))

    def from_semantic(self, text: str, already_found: set[str]) -> list[ExtractedSkill]:
        self._ensure_skill_embeddings()
        names, skill_vecs = self._skill_name_embeddings

        # crude sentence chunking keeps embedding calls cheap on long postings
        chunks = [c.strip() for c in re.split(r"[.\n]", text) if len(c.strip()) > 15][:20]
        if not chunks:
            return []

        embeddings.fit_tfidf_if_needed(chunks)
        chunk_vecs = embeddings.encode(chunks)
        sims = embeddings.cosine_sim(chunk_vecs, skill_vecs)  # (n_chunks, n_skills)
        best_per_skill = sims.max(axis=0)

        out = []
        for name, score in zip(names, best_per_skill):
            if name.lower() in already_found:
                continue
            if score >= self.semantic_threshold:
                out.append(ExtractedSkill(name=name, method="semantic", confidence=float(score)))
        return out

    # -- Orchestration -------------------------------------------------
    def extract(self, title: str, description: str, tags: list[str]) -> list[ExtractedSkill]:
        text = f"{title}\n{description}"

        tag_skills = self.from_source_tags(tags)
        regex_skills = self.from_regex(text)

        found_names = {s.name.lower() for s in tag_skills} | {s.name.lower() for s in regex_skills}

        results = list({s.name.lower(): s for s in (tag_skills + regex_skills)}.values())

        if len(results) < self.semantic_trigger_count and len(description) > 200:
            try:
                results += self.from_semantic(text, found_names)
            except Exception:
                logger.exception("Semantic skill layer failed, continuing without it")

        return results
