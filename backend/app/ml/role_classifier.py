
import logging
import re
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

logger = logging.getLogger("jobintel.ml.role_classifier")

MODEL_PATH = Path(__file__).parent / "artifacts" / "role_classifier.joblib"

ROLE_KEYWORDS = {
    "Data Science / ML": [
        r"machine learning", r"data scientist", r"\bml engineer\b", r"deep learning",
        r"\bnlp\b", r"computer vision", r"\bllm\b", r"\bgenai\b",
    ],
    "Data Engineering": [
        r"data engineer", r"\betl\b", r"data pipeline", r"data warehouse", r"\bairflow\b", r"\bspark\b",
    ],
    "Backend Engineering": [
        r"backend", r"back-end", r"\bapi\b", r"microservices", r"\bserver-side\b",
    ],
    "Frontend Engineering": [
        r"frontend", r"front-end", r"\breact\b", r"\bvue\b", r"\bangular\b", r"ui developer",
    ],
    "Full-Stack Engineering": [
        r"full[- ]stack",
    ],
    "DevOps / Cloud": [
        r"devops", r"site reliability", r"\bsre\b", r"\bkubernetes\b", r"\bterraform\b", r"cloud engineer",
    ],
    "Mobile Engineering": [
        r"\bios\b", r"\bandroid\b", r"mobile developer", r"react native", r"flutter",
    ],
    "QA / Testing": [
        r"\bqa\b", r"quality assurance", r"test automation", r"\bsdet\b",
    ],
}


def weak_label(title: str, description: str) -> str | None:
    text = f"{title} {description}".lower()
    scores = {role: sum(1 for pat in pats if re.search(pat, text)) for role, pats in ROLE_KEYWORDS.items()}
    best_role, best_score = max(scores.items(), key=lambda kv: kv[1])
    return best_role if best_score > 0 else None


class RoleClassifier:
    def __init__(self):
        self.pipeline: Pipeline | None = None
        if MODEL_PATH.exists():
            self.pipeline = joblib.load(MODEL_PATH)

    def train(self, texts: list[str], labels: list[str]) -> dict:
        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(max_features=8000, ngram_range=(1, 2), stop_words="english", min_df=2)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
        ])
        self.pipeline.fit(texts, labels)
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.pipeline, MODEL_PATH)
        train_acc = self.pipeline.score(texts, labels)
        logger.info("Role classifier trained on %d rows, train accuracy %.3f", len(texts), train_acc)
        return {"n_samples": len(texts), "train_accuracy": train_acc, "classes": sorted(set(labels))}

    def predict(self, title: str, description: str) -> str:
        if self.pipeline is None:
            return weak_label(title, description) or "Other"
        text = f"{title} {description}"
        try:
            return self.pipeline.predict([text])[0]
        except Exception:
            return weak_label(title, description) or "Other"
