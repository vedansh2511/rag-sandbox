"""Seed the database by ingesting every markdown file in ./corpus.

Calls the ingest pipeline directly (not via HTTP) so it can run before
the API is up. Idempotent in the sense that it doesn't dedupe — running
twice will double-ingest. Drop the docker volume to reset.

Usage: python -m scripts.seed [--strategy=recursive|semantic]
"""
from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path

from app.chunking import chunk_text
from app.db import get_pool
from app.embeddings import embed_passages


def ingest_file(path: Path, strategy: str) -> tuple[str, int]:
    text = path.read_text(encoding="utf-8")
    chunks = chunk_text(text, strategy=strategy)
    if not chunks:
        return (path.stem, 0)
    vectors = embed_passages([c.text for c in chunks])
    doc_id = uuid.uuid4()
    title = path.stem
    with get_pool().connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO documents (id, source_path, title) VALUES (%s, %s, %s)",
            (doc_id, str(path), title),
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
                    c.index,
                    c.text,
                    vectors[i],
                    strategy,
                    json.dumps(c.metadata),
                )
                for i, c in enumerate(chunks)
            ],
        )
        conn.commit()
    return (title, len(chunks))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", choices=["recursive", "semantic"], default="recursive")
    ap.add_argument("--corpus", default="corpus")
    args = ap.parse_args()

    corpus_dir = Path(args.corpus)
    files = sorted(corpus_dir.glob("*.md"))
    if not files:
        print(f"no markdown files in {corpus_dir}")
        return 1

    print(f"Ingesting {len(files)} files with strategy={args.strategy}...")
    for f in files:
        title, n = ingest_file(f, args.strategy)
        print(f"  {title}: {n} chunks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
