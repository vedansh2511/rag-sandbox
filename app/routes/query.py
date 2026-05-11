"""POST /query — retrieve relevant chunks (and optionally generate an answer)."""
from __future__ import annotations

import time
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.retrieval.types import Hit
from app.retrieval.vector import vector_search

router = APIRouter()

RetrievalMode = Literal["vector", "bm25", "hybrid"]


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    mode: RetrievalMode = "hybrid"
    top_k: int = Field(default_factory=lambda: settings.default_top_k, ge=1, le=50)
    rerank: bool = False
    generate: bool = True


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    score: float


class QueryResponse(BaseModel):
    query: str
    mode: str
    rerank: bool
    answer: str | None
    citations: list[Citation]
    chunks: list[dict]
    latency_ms: dict


def _retrieve(req: QueryRequest) -> list[Hit]:
    if req.mode == "vector":
        return vector_search(req.query, top_k=req.top_k)
    if req.mode == "bm25":
        from app.retrieval.bm25 import bm25_search

        return bm25_search(req.query, top_k=req.top_k)
    if req.mode == "hybrid":
        from app.retrieval.hybrid import hybrid_search

        return hybrid_search(req.query, top_k=req.top_k)
    raise HTTPException(400, f"unknown mode: {req.mode}")


@router.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    timings: dict[str, float] = {}

    final_top_k = req.top_k
    retrieval_req = (
        req.model_copy(update={"top_k": settings.hybrid_candidate_k})
        if req.rerank
        else req
    )

    t0 = time.perf_counter()
    hits = _retrieve(retrieval_req)
    timings["retrieval_ms"] = round((time.perf_counter() - t0) * 1000, 2)

    if req.rerank and hits:
        from app.retrieval.rerank import rerank as rerank_fn

        t1 = time.perf_counter()
        hits = rerank_fn(req.query, hits, top_k=final_top_k)
        timings["rerank_ms"] = round((time.perf_counter() - t1) * 1000, 2)
    else:
        hits = hits[:final_top_k]

    answer: str | None = None
    if req.generate:
        from app.generation import generate_answer

        t2 = time.perf_counter()
        answer = generate_answer(req.query, hits)
        timings["generation_ms"] = round((time.perf_counter() - t2) * 1000, 2)

    return QueryResponse(
        query=req.query,
        mode=req.mode,
        rerank=req.rerank,
        answer=answer,
        citations=[
            Citation(
                chunk_id=h.chunk_id,
                document_id=h.document_id,
                document_title=h.document_title,
                score=h.score,
            )
            for h in hits
        ],
        chunks=[
            {
                "chunk_id": h.chunk_id,
                "document_title": h.document_title,
                "score": h.score,
                "text": h.text,
                "source": h.source,
            }
            for h in hits
        ],
        latency_ms=timings,
    )
