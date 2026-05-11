from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Hit:
    """A single retrieval result. Score semantics depend on the retriever:
    higher-is-better for vector cosine similarity and BM25; for fused
    results it's the RRF score; for reranked results it's the cross-encoder
    relevance score.
    """

    chunk_id: str
    document_id: str
    document_title: str
    text: str
    score: float
    source: str  # "vector" | "bm25" | "hybrid" | "rerank"
