"""Local embeddings via sentence-transformers (BAAI/bge-small-en-v1.5, 384 dims).

bge-small follows the "instruction-tuned for retrieval" convention: queries get a
short instructional prefix; passages do not. We bake that in so callers don't
have to remember the asymmetry.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Sequence

import numpy as np

from app.config import settings

_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def _model():
    # Imported lazily — sentence-transformers pulls torch, which is slow to import.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model)


def embed_passages(texts: Sequence[str]) -> np.ndarray:
    """Embed document chunks. Returns float32 array of shape (n, 384)."""
    vectors = _model().encode(
        list(texts),
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return vectors.astype(np.float32)


def embed_query(text: str) -> np.ndarray:
    """Embed a single query with the bge query-prefix convention."""
    vector = _model().encode(
        _QUERY_PREFIX + text,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return vector.astype(np.float32)
