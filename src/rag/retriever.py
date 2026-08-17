"""Hybrid retrieval: dense + sparse, fused via Reciprocal Rank Fusion,
with artifact_type filtering applied before ranking. See docs/DESIGN.md.
"""

from src.config import RetrievalConfig
from src.models.enums import ArtifactType
from src.rag.dense_index import DenseIndex
from src.rag.models import Chunk, RetrievedChunk
from src.rag.sparse_index import SparseIndex


class HybridRetriever:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._chunks_by_id: dict[str, Chunk] = {}
        self._dense = DenseIndex()
        self._sparse = SparseIndex()

    def build(self, chunks: list[Chunk]) -> None:
        self._chunks = chunks
        self._chunks_by_id = {c.id: c for c in chunks}
        self._dense.build(chunks)
        self._sparse.build(chunks)

    @property
    def is_empty(self) -> bool:
        return not self._chunks

    def retrieve(
        self,
        query: str,
        artifact_type: ArtifactType | None = None,
        top_k: int = RetrievalConfig.top_k,
    ) -> list[RetrievedChunk]:
        if self.is_empty:
            return []

        # Filter first: narrow to the relevant chunk subset before either
        # ranker runs, so e.g. a Charter chunk can never surface when the
        # target is specifically cost-baseline content.
        if artifact_type is not None:
            candidate_ids = [c.id for c in self._chunks if c.artifact_type == artifact_type]
            if not candidate_ids:
                return []
        else:
            candidate_ids = None

        # Over-fetch a bit beyond top_k on each side so RRF has enough
        # signal to fuse from, then truncate to top_k after fusion.
        fetch_k = max(top_k * 3, top_k)
        dense_results = self._dense.search(query, fetch_k, candidate_ids)
        sparse_results = self._sparse.search(query, fetch_k, candidate_ids)

        fused_scores = self._reciprocal_rank_fusion(dense_results, sparse_results)
        ranked_ids = sorted(fused_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

        return [
            RetrievedChunk(chunk=self._chunks_by_id[chunk_id], score=score)
            for chunk_id, score in ranked_ids
        ]

    @staticmethod
    def _reciprocal_rank_fusion(
        dense_results: list[tuple[str, float]],
        sparse_results: list[tuple[str, float]],
        k: int = RetrievalConfig.rrf_k,
    ) -> dict[str, float]:
        scores: dict[str, float] = {}
        for rank, (chunk_id, _) in enumerate(dense_results):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
        for rank, (chunk_id, _) in enumerate(sparse_results):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
        return scores
