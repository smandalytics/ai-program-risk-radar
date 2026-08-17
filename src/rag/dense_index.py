"""Dense (semantic) retrieval: fastembed embeddings + FAISS.

Session-scoped, rebuilt fresh from whatever documents were uploaded -
right-sized for a handful of PMP documents per run (see docs/DESIGN.md),
not production-scale vector infra.
"""

import faiss
import numpy as np

from src.rag.models import Chunk

_MODEL_NAME = "BAAI/bge-small-en-v1.5"  # fastembed default, 512-token limit


class DenseIndex:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._embeddings: np.ndarray | None = None  # (n, dim), L2-normalized
        self._id_to_row: dict[str, int] = {}
        self._embedder = None
        self._faiss_index: faiss.IndexFlatIP | None = None

    def _get_embedder(self):
        if self._embedder is None:
            from fastembed import TextEmbedding

            self._embedder = TextEmbedding(model_name=_MODEL_NAME)
        return self._embedder

    def build(self, chunks: list[Chunk]) -> None:
        self._chunks = chunks
        if not chunks:
            self._embeddings = None
            self._id_to_row = {}
            self._faiss_index = None
            return

        embedder = self._get_embedder()
        vectors = np.array(list(embedder.embed([c.text for c in chunks])), dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self._embeddings = vectors / norms
        self._id_to_row = {c.id: i for i, c in enumerate(chunks)}

        # Exact (non-approximate) inner-product search over normalized
        # vectors = cosine similarity. Used for the unfiltered/full-corpus
        # path; filtered subsets go through direct numpy computation
        # instead (see search()) since standing up a fresh FAISS index per
        # filtered call isn't worth it at this session-scoped corpus size.
        self._faiss_index = faiss.IndexFlatIP(self._embeddings.shape[1])
        self._faiss_index.add(self._embeddings)

    def _embed_query(self, query: str) -> np.ndarray:
        embedder = self._get_embedder()
        vec = np.array(next(embedder.embed([query])), dtype=np.float32)
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else vec

    def search(self, query: str, top_k: int, candidate_ids: list[str] | None = None) -> list[tuple[str, float]]:
        """Returns [(chunk_id, cosine_score), ...] sorted descending.

        When candidate_ids is given (the artifact_type-filtered subset),
        scoring runs only over that subset via direct cosine computation -
        behaviorally identical to FAISS's exact IndexFlatIP search, just
        without standing up a separate FAISS index per filtered call.
        """
        if self._embeddings is None or not self._chunks:
            return []

        query_vec = self._embed_query(query)

        if candidate_ids is None:
            k = min(top_k, len(self._chunks))
            scores, rows = self._faiss_index.search(query_vec.reshape(1, -1), k)
            return [
                (self._chunks[row].id, float(score))
                for row, score in zip(rows[0], scores[0])
                if row != -1
            ]

        rows = [self._id_to_row[cid] for cid in candidate_ids if cid in self._id_to_row]
        if not rows:
            return []
        sub_matrix = self._embeddings[rows]
        sub_scores = sub_matrix @ query_vec
        ranked = sorted(zip(rows, sub_scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [(self._chunks[row].id, float(score)) for row, score in ranked]
