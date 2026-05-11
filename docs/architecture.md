# Architecture

rag-sandbox is a deliberately small RAG system. It exists to make a small number of retrieval engineering decisions visible — not to be a framework. This document walks through the request paths end to end and names the modules that own each step.

## Components

```
┌───────────────┐     ┌────────────────────┐     ┌─────────────────────────┐
│  Markdown     │ →   │ Ingest pipeline    │ →   │ Postgres + pgvector     │
│  documents    │     │  - chunker         │     │  documents              │
└───────────────┘     │  - embedder        │     │  chunks(embedding 384d) │
                      └────────────────────┘     └─────────────────────────┘
                                                              ▲
┌───────────────┐     ┌────────────────────┐                  │
│  User query   │ →   │ Query pipeline     │ ─────────────────┘
└───────────────┘     │  - retriever       │
                      │     vector|bm25|   │
                      │     hybrid (RRF)   │
                      │  - rerank? (flag)  │
                      │  - Gemini answer   │
                      └────────────────────┘
                                ↓
                      ┌────────────────────┐
                      │ Answer + citations │
                      └────────────────────┘
```

## Ingest path

`POST /ingest` accepts a UTF-8 markdown file plus chunking parameters.

1. `app.chunking.chunk_text` dispatches to either the recursive character chunker (`app/chunking/recursive.py`) or the heading-aware semantic chunker (`app/chunking/semantic.py`).
2. `app.embeddings.embed_passages` runs the chunk texts through a local sentence-transformers model (`BAAI/bge-small-en-v1.5`, 384 dims). The model is loaded lazily and cached for the process lifetime.
3. `app.routes.ingest` inserts one row in `documents` and `len(chunks)` rows in `chunks`, all in a single transaction. The strategy used at ingest time is persisted in `chunks.strategy` so the eval can compare strategies later.

The embedding column is `vector(384)` and indexed with an HNSW index using `vector_cosine_ops`. The pgvector Python adapter handles the conversion of numpy arrays to and from the wire format.

## Query path

`POST /query` is the integration point for the three retrievers, the optional reranker, and the generator. The request specifies a `mode` (`vector`, `bm25`, `hybrid`) and an optional `rerank` flag and `generate` flag.

1. **Retrieval.** `app.retrieval.vector.vector_search` runs a pgvector cosine ANN query. `app.retrieval.bm25.bm25_search` rebuilds an in-memory BM25 index from every chunk in the database per query (intentionally naive — see `docs/tradeoffs.md`). `app.retrieval.hybrid.hybrid_search` runs both and merges them with `reciprocal_rank_fusion` at `k=60`.
2. **Rerank (optional).** When `rerank=true`, the retriever is asked for a wider candidate set (`HYBRID_CANDIDATE_K`, default 20), and `app.retrieval.rerank.rerank` re-scores those candidates with a local cross-encoder (`ms-marco-MiniLM-L-6-v2`) before truncating to the requested `top_k`.
3. **Generation.** `app.generation.generate_answer` calls Gemini 2.5 Flash with a system prompt that requires `[n]` citations and refuses if no chunks were retrieved. The model is invoked only when there is context to ground on; an empty retrieval short-circuits to a fixed refusal string with no API call.
4. The response carries an answer, the citation list, the chunk texts that the answer was grounded on, and a per-stage latency breakdown.

## Eval path

`POST /eval` accepts a list of `(query, relevant_documents)` items and runs all four configs (`vector`, `bm25`, `hybrid`, `hybrid_rerank`) against the same set, producing recall@1/3/5, MRR, and a markdown table. The CLI runner `scripts/run_eval.py` does the same thing from `eval_set.json`. See `docs/eval-methodology.md` for the rationale behind document-level labels and binary recall.

## Out of scope, on purpose

- No LangChain / LlamaIndex. The integration glue between FastAPI, the sentence-transformers calls, the pgvector queries, and Gemini's SDK is ~800 lines of code. A framework here would obscure the moving parts the project is trying to make visible. Documented in `docs/tradeoffs.md`.
- No auth, no rate limiting, no per-user state. The API is single-tenant by construction.
- No frontend. The deliverable is the API and the eval numbers.
