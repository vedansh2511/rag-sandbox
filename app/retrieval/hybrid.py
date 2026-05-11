"""Hybrid retrieval via Reciprocal Rank Fusion.

RRF score for chunk c:
    score(c) = sum over retrievers r of  1 / (k + rank_r(c))

where rank starts at 1 for the top hit. k=60 is the convention from the
original RRF paper (Cormack et al., 2009) — it down-weights tail hits
enough that adding more retrievers stays additive rather than noisy.

We deliberately do NOT normalise+weight raw scores (the obvious
alternative). Vector cosine similarity and BM25 live on incompatible
scales, and any weighting we pick is corpus-specific tuning we can't
justify in a demo. RRF only uses ranks, which sidesteps that entirely.
This trade-off is documented in docs/tradeoffs.md.
"""
from __future__ import annotations

from app.retrieval.types import Hit


def reciprocal_rank_fusion(
    ranked_lists: list[list[Hit]],
    k: int = 60,
) -> list[Hit]:
    """Fuse multiple ranked Hit lists into one ordering via RRF.

    The returned `Hit.score` is the RRF score; `Hit.source` is "hybrid".
    Per-chunk text/title/doc are taken from whichever input list saw the
    chunk first (rank-1 occurrence).
    """
    fused: dict[str, dict] = {}
    for hits in ranked_lists:
        for rank, hit in enumerate(hits, start=1):
            entry = fused.setdefault(
                hit.chunk_id,
                {"hit": hit, "score": 0.0},
            )
            entry["score"] += 1.0 / (k + rank)
    ordered = sorted(fused.values(), key=lambda e: e["score"], reverse=True)
    out: list[Hit] = []
    for e in ordered:
        h: Hit = e["hit"]
        out.append(
            Hit(
                chunk_id=h.chunk_id,
                document_id=h.document_id,
                document_title=h.document_title,
                text=h.text,
                score=e["score"],
                source="hybrid",
            )
        )
    return out


def hybrid_search(query: str, top_k: int = 5) -> list[Hit]:
    """Run vector and BM25 retrieval and fuse with RRF.

    Each retriever is asked for `hybrid_candidate_k` candidates so the
    fusion has enough rank signal — asking for only `top_k` from each
    side would frequently leave one retriever's strong-but-not-top hits
    out of the fusion entirely.
    """
    from app.config import settings
    from app.retrieval.bm25 import bm25_search
    from app.retrieval.vector import vector_search

    candidate_k = max(settings.hybrid_candidate_k, top_k)
    vec_hits = vector_search(query, top_k=candidate_k)
    bm_hits = bm25_search(query, top_k=candidate_k)
    fused = reciprocal_rank_fusion([vec_hits, bm_hits], k=settings.rrf_k)
    return fused[:top_k]
