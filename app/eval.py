"""Eval harness: recall@k and MRR over a labeled set, per retrieval config.

**Label semantics.** Each eval item lists `relevant_documents` (document
titles) rather than `relevant_chunk_ids`. Two reasons:

1. Chunk IDs are UUIDs minted at ingest time, so they don't survive
   re-chunking or re-ingestion. Labeling by document title means the
   eval set is a stable artifact you can keep in git alongside the
   corpus.
2. For RAG, what matters is whether the *generator* receives at least
   one chunk that grounds the answer — i.e. coverage at the document
   level. Asking for an exact chunk match overstates retriever
   sensitivity to chunking choices, which is a separate axis.

A hit "counts" if its `document_title` is in the item's
`relevant_documents`. Documented in docs/eval-methodology.md.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Literal

from app.retrieval.types import Hit

ConfigName = Literal["vector", "bm25", "hybrid", "hybrid_rerank"]


@dataclass
class EvalItem:
    query: str
    relevant_documents: list[str]


@dataclass
class ConfigMetrics:
    config: str
    recall_at_1: float
    recall_at_3: float
    recall_at_5: float
    mrr: float
    n: int


def load_eval_set(path: str | Path) -> list[EvalItem]:
    data = json.loads(Path(path).read_text())
    return [
        EvalItem(query=d["query"], relevant_documents=list(d["relevant_documents"]))
        for d in data
    ]


def _retrieve(config: ConfigName, query: str, top_k: int) -> list[Hit]:
    # Lazy imports keep this module import-light so pure-logic tests
    # (recall, MRR, table formatting) don't pull torch/sentence-transformers.
    if config == "vector":
        from app.retrieval.vector import vector_search

        return vector_search(query, top_k=top_k)
    if config == "bm25":
        from app.retrieval.bm25 import bm25_search

        return bm25_search(query, top_k=top_k)
    if config == "hybrid":
        from app.retrieval.hybrid import hybrid_search

        return hybrid_search(query, top_k=top_k)
    if config == "hybrid_rerank":
        from app.retrieval.hybrid import hybrid_search
        from app.retrieval.rerank import rerank

        candidates = hybrid_search(query, top_k=max(20, top_k))
        return rerank(query, candidates, top_k=top_k)
    raise ValueError(f"unknown config: {config}")


def _first_relevant_rank(hits: list[Hit], relevant: set[str]) -> int | None:
    """1-indexed rank of first relevant hit; None if no relevant hit."""
    for i, h in enumerate(hits, start=1):
        if h.document_title in relevant:
            return i
    return None


def _recall_at(hits: list[Hit], relevant: set[str], k: int) -> float:
    """Binary recall: 1 if any of the top-k hits is relevant, else 0."""
    return 1.0 if any(h.document_title in relevant for h in hits[:k]) else 0.0


def evaluate_config(
    config: ConfigName,
    items: Iterable[EvalItem],
    top_k: int = 5,
    progress: Callable[[str], None] | None = None,
) -> ConfigMetrics:
    items = list(items)
    r1 = r3 = r5 = 0.0
    rr_sum = 0.0
    for item in items:
        relevant = set(item.relevant_documents)
        hits = _retrieve(config, item.query, top_k=max(5, top_k))
        r1 += _recall_at(hits, relevant, 1)
        r3 += _recall_at(hits, relevant, 3)
        r5 += _recall_at(hits, relevant, 5)
        rank = _first_relevant_rank(hits, relevant)
        rr_sum += (1.0 / rank) if rank else 0.0
        if progress:
            progress(f"{config}: {item.query[:60]}")
    n = len(items)
    return ConfigMetrics(
        config=config,
        recall_at_1=r1 / n if n else 0.0,
        recall_at_3=r3 / n if n else 0.0,
        recall_at_5=r5 / n if n else 0.0,
        mrr=rr_sum / n if n else 0.0,
        n=n,
    )


def evaluate_all(items: Iterable[EvalItem], top_k: int = 5) -> list[ConfigMetrics]:
    items = list(items)
    configs: list[ConfigName] = ["vector", "bm25", "hybrid", "hybrid_rerank"]
    return [evaluate_config(c, items, top_k=top_k) for c in configs]


def format_markdown_table(results: list[ConfigMetrics]) -> str:
    header = "| Config | Recall@1 | Recall@3 | Recall@5 | MRR | N |"
    sep = "|---|---|---|---|---|---|"
    rows = [
        f"| `{r.config}` | {r.recall_at_1:.3f} | {r.recall_at_3:.3f} "
        f"| {r.recall_at_5:.3f} | {r.mrr:.3f} | {r.n} |"
        for r in results
    ]
    return "\n".join([header, sep, *rows])
