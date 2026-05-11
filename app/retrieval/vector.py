"""Vector retrieval over pgvector with cosine distance."""
from __future__ import annotations

from app.db import get_pool
from app.embeddings import embed_query
from app.retrieval.types import Hit


def vector_search(query: str, top_k: int = 5) -> list[Hit]:
    """Return the top_k chunks ranked by cosine similarity to the query embedding.

    Score is `1 - cosine_distance` (so higher is better), matching the convention
    used by BM25 and the cross-encoder reranker.
    """
    qvec = embed_query(query)
    with get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT c.id, c.document_id, d.title, c.text,
                   1 - (c.embedding <=> %s) AS score
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            ORDER BY c.embedding <=> %s
            LIMIT %s
            """,
            (qvec, qvec, top_k),
        )
        rows = cur.fetchall()
    return [
        Hit(
            chunk_id=str(r[0]),
            document_id=str(r[1]),
            document_title=r[2],
            text=r[3],
            score=float(r[4]),
            source="vector",
        )
        for r in rows
    ]
