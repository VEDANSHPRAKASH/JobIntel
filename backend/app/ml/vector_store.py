
import logging
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger("jobintel.ml.vector_store")

try:
    import faiss
    _HAS_FAISS = True
except ImportError:
    _HAS_FAISS = False
    logger.warning("faiss-cpu not installed; using numpy brute-force search instead")


@dataclass
class SearchResult:
    index: int
    score: float


class VectorIndex:

    def __init__(self, dim: int):
        self.dim = dim
        self._vectors: np.ndarray | None = None
        if _HAS_FAISS:
            self._index = faiss.IndexFlatIP(dim)   # inner product == cosine sim on normalized vectors
        else:
            self._index = None

    def build(self, vectors: np.ndarray) -> None:
        vectors = np.ascontiguousarray(vectors.astype("float32"))
        if _HAS_FAISS:
            self._index = faiss.IndexFlatIP(vectors.shape[1])
            self._index.add(vectors)
        self._vectors = vectors

    def search(self, query: np.ndarray, top_k: int = 10) -> list[SearchResult]:
        query = np.ascontiguousarray(query.astype("float32")).reshape(1, -1)
        if _HAS_FAISS and self._index is not None and self._index.ntotal > 0:
            scores, idxs = self._index.search(query, min(top_k, self._index.ntotal))
            return [SearchResult(int(i), float(s)) for i, s in zip(idxs[0], scores[0]) if i != -1]

        if self._vectors is None or len(self._vectors) == 0:
            return []
        sims = (self._vectors @ query.T).ravel()
        top_idx = np.argsort(-sims)[:top_k]
        return [SearchResult(int(i), float(sims[i])) for i in top_idx]
