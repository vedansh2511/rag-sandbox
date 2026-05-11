# Design trade-offs

Every choice in this project has an alternative that would also have been defensible. This document names eight of them and is explicit about cost and benefit. The format is `We chose X over Y because Z. The cost of this choice is W.`

## 1. pgvector over a dedicated vector database

**We chose** Postgres with the pgvector extension over Pinecone, Weaviate, or Qdrant.

**Because** the operational story is dramatically simpler. A team that already runs Postgres can add semantic search without standing up a new database, replicating it, monitoring it, or paying a managed-service fee. Vector queries can join against ordinary metadata tables and participate in transactions, which simplifies pipelines that mix retrieval with row-level filters.

**The cost** is a lower operational ceiling. pgvector scales further than people expect, but a single Postgres instance is not the right home for billions of vectors with sub-millisecond p99. For application-tier retrieval workloads — millions of vectors, tens of QPS — it is more than enough. This project does not approach that ceiling, so the trade-off is one-sided.

## 2. Local sentence-transformers embeddings over an API embeddings model

**We chose** `BAAI/bge-small-en-v1.5` running in-process via sentence-transformers (384 dims) over OpenAI `text-embedding-3-small` (1536 dims) or Gemini `embedding-001`.

**Because** the demo is portable. Anyone with the repo can `pip install`, `docker compose up`, `python -m scripts.seed`, and run the eval without provisioning an additional API key. There is no per-chunk API cost during ingest, no rate-limit headache, and no network dependency in the inner loop.

**The cost** is a lower quality ceiling. `bge-small` is competitive on the MTEB retrieval leaderboard for its size but a frontier proprietary embedding model would likely improve recall@k on a harder corpus. For a 12-document portfolio demo, the ceiling is not the binding constraint.

## 3. Reciprocal Rank Fusion over weighted score fusion

**We chose** RRF for combining vector and BM25 results over a weighted sum of normalised scores.

**Because** RRF uses only ranks, not raw scores, which sidesteps the awkward fact that cosine similarity (bounded [-1, 1]) and BM25 scores (unbounded positive) live on incompatible scales. Any weighted-sum scheme requires per-corpus tuning of the weight, and the tuned weight does not generalise to a different corpus. RRF is robust without tuning.

**The cost** is that RRF discards information — the *gap* between rank 1 and rank 2 in each retriever — that a well-tuned score fusion could in principle exploit. In practice the benefit of tuning rarely justifies the maintenance burden of a per-corpus weight, and the production literature has converged on RRF for the same reason we did.

## 4. Reranker as an opt-in flag over reranker as default

**We chose** to leave the cross-encoder reranker off by default, opt-in per request via `?rerank=true`.

**Because** the reranker adds material latency (tens to hundreds of milliseconds for top-20 over a CPU cross-encoder, depending on hardware), and not every query benefits equally. Making it opt-in lets callers choose per-query whether the latency is worth it, and forces the eval to compare hybrid against hybrid+rerank head-to-head — which makes the cost of the reranker visible rather than invisible.

**The cost** is that the default `/query` response is slightly worse than it could be. Users who want the best-quality answer have to know to add the flag. This is the right framing for a system whose audience reads the docs; it would be the wrong framing for a product where users do not.

## 5. Recursive chunking as default, semantic as opt-in

**We chose** recursive character chunking as the default; semantic (heading-aware) chunking is an opt-in `strategy=semantic` parameter on `/ingest`.

**Because** recursive chunking degrades gracefully on corpora without consistent structure, and semantic chunking does not. A heading-aware chunker on a corpus of long unsegmented PDFs collapses into "one chunk per document," which is worse than naive windowing. Defaulting to the safe choice avoids silent failure on corpora the developer has not inspected.

**The cost** is that on this specific corpus — short, heading-organised, well-edited markdown — the default is *not* the best choice. The eval pipeline supports re-ingesting under each strategy and comparing recall@k. Once a corpus is characterised, the right strategy for it can be set explicitly.

## 6. In-memory BM25 rebuild per query over Postgres full-text search

**We chose** to load every chunk from Postgres and build a fresh `rank_bm25` index per query.

**Because** the implementation is twelve lines of Python and easy to read. The whole point of the project is to make retrieval engineering decisions visible, not to optimise a single-tenant demo for throughput.

**The cost** is obvious: O(N) per query in the corpus size. The production version would live inside Postgres as a `tsvector` column with a GIN index, scored with `ts_rank` (or with the upcoming `pg_trgm` BM25 variant, or with `paradedb`). At demo scale (hundreds of chunks) the rebuild cost is negligible. At ten-thousand-chunk scale it becomes a problem.

## 7. Refuse on no-context over always-answer

**We chose** to short-circuit generation when retrieval returns no chunks: the API returns a fixed refusal string with no LLM call.

**Because** the cheapest way to prevent ungrounded hallucination is to not invoke the model at all. The generator's system prompt also instructs it to refuse if the retrieved context is irrelevant, as a second line of defence. This double-guards against the most damaging failure mode in a RAG system — a confidently-wrong answer with no chunks to ground it.

**The cost** is that some queries the system could plausibly answer from the model's parametric knowledge get refused. That is the intended behaviour; if the goal were to also answer from parametric knowledge the system would not be a RAG system.

## 8. Raw SDKs over LangChain or LlamaIndex

**We chose** the raw `google-genai` SDK plus thin orchestration over a framework like LangChain or LlamaIndex.

**Because** the integration surface is small (one embeddings call, one LLM call, three retrievers, one fusion algorithm) and the cost of debugging a framework's abstractions when something goes wrong is high. Raw SDK calls keep the cause-and-effect path through the code obvious, which matters more than line count at this scale.

**The cost** is that we have written the orchestration we would otherwise have inherited. At larger scale — many retrievers, many models, many prompt variants under A/B — a framework starts paying for itself. We are nowhere near that scale, and the project's audience benefits more from seeing the moving parts than from seeing a `Chain` object.
