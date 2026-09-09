import logging
import os
import threading
from typing import Optional

import numpy as np

logger = logging.getLogger("jobintel.ml.embeddings")

_MODEL_NAME = os.getenv("JOBINTEL_EMBEDDING_MODEL", "all-MiniLM-L6-v2")

_lock = threading.Lock()
_state = {"backend": None, "model": None, "vectorizer": None}


def _load():
    with _lock:
        if _state["backend"] is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
            _state["model"] = SentenceTransformer(_MODEL_NAME)
            _state["backend"] = "sentence-transformers"
            logger.info("Embedding backend: sentence-transformers (%s)", _MODEL_NAME)
        except Exception as exc:  # network unavailable, package missing, etc.
            logger.warning("sentence-transformers unavailable (%s); falling back to TF-IDF", exc)
            from sklearn.feature_extraction.text import TfidfVectorizer
            _state["vectorizer"] = TfidfVectorizer(max_features=4096, stop_words="english")
            _state["backend"] = "tfidf"


def backend_name() -> str:
    _load()
    return _state["backend"]


def fit_tfidf_if_needed(corpus: list[str]) -> None:
    
    _load()
    if _state["backend"] == "tfidf" and corpus and not hasattr(_state["vectorizer"], "vocabulary_"):
        _state["vectorizer"].fit(corpus)


def encode(texts: list[str]) -> np.ndarray:
    _load()
    if not texts:
        return np.zeros((0, 384), dtype="float32")

    if _state["backend"] == "sentence-transformers":
        vecs = _state["model"].encode(texts, show_progress_bar=False, normalize_embeddings=True)
        return np.asarray(vecs, dtype="float32")

    # TF-IDF fallback — vectorizer must already be fit (see fit_tfidf_if_needed)
    vec = _state["vectorizer"]
    try:
        matrix = vec.transform(texts)
    except Exception:
        # not fit yet (e.g. cold call) — fit on this batch as a best effort
        matrix = vec.fit_transform(texts)
    arr = matrix.toarray().astype("float32")
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return arr / norms


def cosine_sim(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a: (n, d) already-normalized, b: (m, d) already-normalized -> (n, m)"""
    return a @ b.T
