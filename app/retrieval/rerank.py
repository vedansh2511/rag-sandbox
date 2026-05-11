"""Cross-encoder reranker (sentence-transformers ms-marco-MiniLM-L-6-v2).

Why cross-encoder over bi-encoder for the rerank step:
the first-stage retrievers (vector, BM25) encode query and document
independently, which is fast at scale but limits how finely the model
can compare them. The cross-encoder concatenates [query, chunk] and runs
both through the model jointly — much higher quality at much higher
cost, which is why it's only viable on the small candidate set
returned by first-stage retrieval. The latency cost (~tens to hundreds
of ms for top-20) is logged on every query so it can be discussed
honestly in docs/hybrid-search.md.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Sequence

from app.config import settings
from app.retrieval.types import Hit


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(settings.rerank_model)


def rerank(query: str, hits: Sequence[Hit], top_k: int) -> list[Hit]:
    """Re-score `hits` with a cross-encoder and return the top_k by relevance."""
    if not hits:
        return []
    pairs = [(query, h.text) for h in hits]
    scores = _model().predict(pairs, show_progress_bar=False)
    rescored = [
        Hit(
            chunk_id=h.chunk_id,
            document_id=h.document_id,
            document_title=h.document_title,
            text=h.text,
            score=float(s),
            source="rerank",
        )
        for h, s in zip(hits, scores)
    ]
    rescored.sort(key=lambda h: h.score, reverse=True)
    return rescored[:top_k]
