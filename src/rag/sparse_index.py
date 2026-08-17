"""Sparse (keyword) retrieval: BM25 via rank_bm25.

Catches exact-term matches dense embeddings tend to blur - risk IDs,
acronyms (OPA, EEF, WBS), proper nouns, dates, numeric thresholds. See
docs/DESIGN.md.
"""

import re

from rank_bm25 import BM25Okapi

from src.rag.models import Chunk

_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text)]


class SparseIndex:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._bm25: BM25Okapi | None = None

    def build(self, chunks: list[Chunk]) -> None:
        self._chunks = chunks
        if not chunks:
            self._bm25 = None
            return
        tokenized = [_tokenize(c.text) for c in chunks]
        self._bm25 = BM25Okapi(tokenized)

    def search(self, query: str, top_k: int, candidate_ids: list[str] | None = None) -> list[tuple[str, float]]:
        if not self._chunks:
            return []

        if candidate_ids is None:
            candidates = list(enumerate(self._chunks))
        else:
            candidate_id_set = set(candidate_ids)
            candidates = [(i, c) for i, c in enumerate(self._chunks) if c.id in candidate_id_set]
        if not candidates:
            return []

        query_tokens = _tokenize(query)

        if candidate_ids is None:
            scores = self._bm25.get_scores(query_tokens)
            ranked = sorted(((i, scores[i]) for i, _ in candidates), key=lambda x: x[1], reverse=True)[:top_k]
        else:
            # Fresh BM25 over just the filtered subset - IDF should reflect
            # the candidate pool being ranked, not the whole corpus.
            sub_tokenized = [_tokenize(c.text) for _, c in candidates]
            sub_bm25 = BM25Okapi(sub_tokenized)
            sub_scores = sub_bm25.get_scores(query_tokens)
            ranked = sorted(zip((i for i, _ in candidates), sub_scores), key=lambda x: x[1], reverse=True)[:top_k]

        return [(self._chunks[i].id, float(score)) for i, score in ranked]
