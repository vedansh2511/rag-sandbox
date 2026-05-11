"""Semantic chunker — split on markdown heading boundaries, then on
paragraph clusters within over-large sections.

The intuition: a well-structured markdown document already encodes its
own topic boundaries. Respecting them gives chunks with coherent
subject matter, at the cost of variance in chunk size — which is the
primary failure mode (variance hurts BM25 length normalisation and can
let some chunks dominate retrieval). Documented in docs/chunking.md.
"""
from __future__ import annotations

import re

from app.chunking.base import Chunk

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)


def _split_on_headings(text: str) -> list[tuple[str, str]]:
    """Return (heading_path, body) pairs. First section may have empty heading."""
    matches = list(_HEADING_RE.finditer(text))
    if not matches:
        return [("", text)]
    sections: list[tuple[str, str]] = []
    if matches[0].start() > 0:
        sections.append(("", text[: matches[0].start()]))
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        heading = m.group(2).strip()
        body = text[start:end].strip()
        if body:
            sections.append((heading, body))
    return sections


def _cluster_paragraphs(body: str, target_size: int) -> list[str]:
    """Greedy-pack paragraphs up to target_size chars. Splits oversized
    paragraphs by sentence."""
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    out: list[str] = []
    buf = ""
    for p in paragraphs:
        if len(p) > target_size:
            if buf:
                out.append(buf)
                buf = ""
            # Sentence-split the giant paragraph.
            sentences = re.split(r"(?<=[.!?])\s+", p)
            sbuf = ""
            for s in sentences:
                if len(sbuf) + len(s) + 1 <= target_size:
                    sbuf = (sbuf + " " + s).strip()
                else:
                    if sbuf:
                        out.append(sbuf)
                    sbuf = s
            if sbuf:
                out.append(sbuf)
            continue
        if len(buf) + len(p) + 2 <= target_size:
            buf = (buf + "\n\n" + p).strip()
        else:
            if buf:
                out.append(buf)
            buf = p
    if buf:
        out.append(buf)
    return out


def semantic_chunks(
    text: str,
    chunk_size: int = 1200,
    chunk_overlap: int = 0,  # ignored; semantic strategy doesn't use overlap
) -> list[Chunk]:
    """Chunk by markdown headings, packing paragraphs up to ~chunk_size chars.

    `chunk_overlap` is accepted for API symmetry with the recursive
    chunker but unused — semantic chunks already respect topic
    boundaries, so overlapping them would dilute that signal.
    """
    text = text.strip()
    if not text:
        return []

    chunks: list[Chunk] = []
    idx = 0
    for heading, body in _split_on_headings(text):
        for piece in _cluster_paragraphs(body, target_size=chunk_size):
            chunks.append(
                Chunk(
                    text=piece if not heading else f"# {heading}\n\n{piece}",
                    index=idx,
                    metadata={
                        "strategy": "semantic",
                        "heading": heading,
                        "chunk_size": chunk_size,
                    },
                )
            )
            idx += 1
    return chunks
