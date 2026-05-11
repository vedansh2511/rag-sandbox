"""Recursive character chunker.

Splits on the strongest available boundary (paragraph → line → sentence →
word → char), packing into windows of `chunk_size` characters with
`chunk_overlap` of trailing context carried into the next chunk. Fast,
predictable, and surface-blind — failure modes (broken sentences, lost
topic structure) are documented in docs/chunking.md.
"""
from __future__ import annotations

from app.chunking.base import Chunk

_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def _split_by_separators(text: str, separators: list[str]) -> list[str]:
    """Recursively split until every piece is at most one separator-level small."""
    if not text:
        return []
    sep = separators[0]
    rest = separators[1:]
    if sep == "":
        return list(text)
    parts = text.split(sep)
    # Re-attach the separator to all but the last fragment so reconstruction
    # via "".join(...) yields the original (modulo final separator).
    rejoined: list[str] = []
    for i, p in enumerate(parts):
        if i < len(parts) - 1:
            rejoined.append(p + sep)
        elif p:
            rejoined.append(p)
    if not rest:
        return rejoined
    # If any single fragment is still too large for one chunk we will refine
    # it later inside `_pack`; for now, return one level of splits.
    return rejoined


def _refine(piece: str, chunk_size: int, separators: list[str]) -> list[str]:
    if len(piece) <= chunk_size or not separators:
        return [piece]
    head = _split_by_separators(piece, separators)
    if len(head) == 1:
        # No further split possible at this level; descend.
        return _refine(piece, chunk_size, separators[1:])
    out: list[str] = []
    for p in head:
        if len(p) > chunk_size:
            out.extend(_refine(p, chunk_size, separators[1:]))
        else:
            out.append(p)
    return out


def recursive_character_chunks(
    text: str,
    chunk_size: int = 800,
    chunk_overlap: int = 100,
) -> list[Chunk]:
    """Chunk `text` into windows of ~`chunk_size` chars with `chunk_overlap` overlap.

    Returns an empty list for empty/whitespace-only input.
    """
    text = text.strip()
    if not text:
        return []
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    pieces = _refine(text, chunk_size, _SEPARATORS)

    # Greedy pack: accumulate pieces until adding the next would exceed
    # chunk_size, then start a new buffer seeded with the tail of the
    # previous one (the overlap window).
    chunks: list[str] = []
    buf = ""
    for piece in pieces:
        if not piece:
            continue
        if len(buf) + len(piece) <= chunk_size:
            buf += piece
            continue
        if buf:
            chunks.append(buf)
            tail = buf[-chunk_overlap:] if chunk_overlap else ""
            buf = tail + piece
        else:
            # Single piece larger than chunk_size after refinement — emit alone.
            chunks.append(piece)
            buf = ""
    if buf:
        chunks.append(buf)

    return [
        Chunk(
            text=c.strip(),
            index=i,
            metadata={
                "strategy": "recursive",
                "chunk_size": chunk_size,
                "chunk_overlap": chunk_overlap,
            },
        )
        for i, c in enumerate(chunks)
        if c.strip()
    ]
