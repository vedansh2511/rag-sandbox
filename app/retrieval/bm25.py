"""BM25 lexical retrieval.

Intentionally naive: pulls every chunk out of Postgres and builds a
fresh in-memory BM25 index per query. This is the right shape for a
demo (small corpora, easy to read) and the wrong shape for production
(O(N) rebuild). The production version would live inside Postgres as a
`tsvector` GIN index — covered in docs/tradeoffs.md.
"""
from __future__ import annotations

import re

from rank_bm25 import BM25Okapi

from app.db import get_pool
from app.retrieval.types import Hit

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokens. Preserves digits and acronyms (e.g. 'BM25')."""
    return [t.lower() for t in _TOKEN_RE.findall(text)]


def _load_corpus() -> tuple[list[dict], list[list[str]]]:
    with get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT c.id, c.document_id, d.title, c.text
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            """
        )
        rows = cur.fetchall()
    records = [
        {
            "chunk_id": str(r[0]),
            "document_id": str(r[1]),
            "document_title": r[2],
            "text": r[3],
        }
        for r in rows
    ]
    tokens = [tokenize(r["text"]) for r in records]
    return records, tokens


def bm25_search(query: str, top_k: int = 5) -> list[Hit]:
    records, tokens = _load_corpus()
    if not records:
        return []
    bm25 = BM25Okapi(tokens)
    q_tokens = tokenize(query)
    scores = bm25.get_scores(q_tokens)

    ranked = sorted(
        zip(records, scores), key=lambda rs: rs[1], reverse=True
    )[:top_k]
    return [
        Hit(
            chunk_id=r["chunk_id"],
            document_id=r["document_id"],
            document_title=r["document_title"],
            text=r["text"],
            score=float(score),
            source="bm25",
        )
        for r, score in ranked
        if score > 0
    ]
