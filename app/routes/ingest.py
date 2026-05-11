"""POST /ingest — accept a markdown document, chunk, embed, persist."""
from __future__ import annotations

import json
import uuid
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.chunking import chunk_text
from app.db import get_pool
from app.embeddings import embed_passages

router = APIRouter()


class IngestResponse(BaseModel):
    document_id: str
    title: str
    strategy: str
    chunks: int


@router.post("/ingest", response_model=IngestResponse)
async def ingest(
    file: UploadFile = File(...),
    strategy: Literal["recursive", "semantic"] = Form("recursive"),
    chunk_size: int = Form(800),
    chunk_overlap: int = Form(100),
    title: str | None = Form(None),
) -> IngestResponse:
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        raise HTTPException(400, f"file must be utf-8 text: {e}") from e

    chunks = chunk_text(
        text,
        strategy=strategy,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    if not chunks:
        raise HTTPException(400, "document produced zero chunks")

    vectors = embed_passages([c.text for c in chunks])

    doc_id = uuid.uuid4()
    resolved_title = title or file.filename or str(doc_id)

    with get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO documents (id, source_path, title) VALUES (%s, %s, %s)",
            (doc_id, file.filename or "uploaded", resolved_title),
        )
        cur.executemany(
            """
            INSERT INTO chunks (id, document_id, chunk_index, text, embedding, strategy, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    uuid.uuid4(),
                    doc_id,
                    chunk.index,
                    chunk.text,
                    vectors[i],
                    strategy,
                    json.dumps(chunk.metadata),
                )
                for i, chunk in enumerate(chunks)
            ],
        )
        conn.commit()

    return IngestResponse(
        document_id=str(doc_id),
        title=resolved_title,
        strategy=strategy,
        chunks=len(chunks),
    )
