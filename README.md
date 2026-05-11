# rag-sandbox

A small, production-shaped RAG system that compares chunking strategies, hybrid retrieval (BM25 + dense vectors fused with RRF), and a cross-encoder reranker on a hand-labeled eval set. Built to make retrieval engineering decisions visible — not to be a framework.

## Architecture

```mermaid
flowchart LR
    classDef ingest fill:#E8F1FF,stroke:#3B82F6,stroke-width:1px,color:#1E3A8A;
    classDef store  fill:#FEF3C7,stroke:#D97706,stroke-width:1px,color:#78350F;
    classDef retr   fill:#ECFDF5,stroke:#10B981,stroke-width:1px,color:#065F46;
    classDef rerank fill:#FCE7F3,stroke:#DB2777,stroke-width:1px,color:#831843;
    classDef gen    fill:#EDE9FE,stroke:#7C3AED,stroke-width:1px,color:#4C1D95;
    classDef io     fill:#F1F5F9,stroke:#64748B,stroke-width:1px,color:#0F172A;

    subgraph Ingest["📥 Ingest"]
        direction LR
        MD["Markdown docs"]:::io
        CH["Chunker<br/><i>recursive · semantic</i>"]:::ingest
        EMB["bge-small-en-v1.5<br/><i>384 dims</i>"]:::ingest
        MD --> CH --> EMB
    end

    PG[("Postgres<br/>+ pgvector")]:::store
    EMB --> PG

    subgraph Query["🔎 Query"]
        direction LR
        Q["User query"]:::io
        R{{"Retriever"}}:::retr
        VEC["Vector<br/><i>pgvector cosine</i>"]:::retr
        BM["BM25<br/><i>rank_bm25</i>"]:::retr
        RRF["RRF<br/><i>k = 60</i>"]:::retr
        RR{{"rerank?"}}:::rerank
        XENC["Cross-encoder<br/><i>ms-marco-MiniLM-L-6-v2</i>"]:::rerank
        GEN["Gemini 2.5 Flash<br/><i>grounded + cited</i>"]:::gen
        A["Answer + citations"]:::io

        Q --> R
        R --> VEC
        R --> BM
        VEC --> RRF
        BM --> RRF
        RRF --> RR
        RR -- yes --> XENC --> GEN
        RR -- no --> GEN
        GEN --> A
    end

    PG -. "lookup" .-> VEC
    PG -. "lookup" .-> BM
```

## Quick start

You need Docker (running), Python 3.11+, and a Gemini API key.

```bash
cp .env.example .env                                # then put your key in .env
docker compose up -d                                # starts Postgres + pgvector on :5433
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.seed                              # chunk + embed corpus/, store in db
python -m scripts.run_eval                          # produces the recall@k table below
uvicorn app.main:app --reload                       # API on :8000
```

Then:

```bash
curl -s :8000/query -H 'content-type: application/json' \
  -d '{"query":"What does RAG stand for?","mode":"hybrid","rerank":true}' | jq
```

## Eval results

The headline comparison. Higher is better for every column. Four retrieval configs on the same 15-query labeled set in `eval_set.json`.

<!-- BEGIN: eval-table -->
| Config | Recall@1 | Recall@3 | Recall@5 | MRR | N |
|---|---|---|---|---|---|
| `vector` | _populate via `python -m scripts.run_eval`_ | | | | 15 |
| `bm25` | | | | | 15 |
| `hybrid` | | | | | 15 |
| `hybrid_rerank` | | | | | 15 |
<!-- END: eval-table -->

> **To populate this table:** start Docker, run `python -m scripts.seed`, then `python -m scripts.run_eval > /tmp/eval.md` and paste the table contents between the `<!-- BEGIN -->` and `<!-- END -->` markers. The numbers are intentionally not hardcoded — running the eval yourself is part of the demo.

The categories represented in the eval set (`acronym`, `version-string`, `named-entity`, `paraphrase`, `semantic`) are designed to expose where pure-vector retrieval fails and where BM25 fails. See `docs/hybrid-search.md` for the failure-mode walkthrough that motivates the comparison.

## Project layout

```
rag-sandbox/
├── README.md                    pitch + quick start + eval table
├── docs/
│   ├── architecture.md          system walkthrough
│   ├── chunking.md              recursive vs semantic, failure modes for each
│   ├── hybrid-search.md         why production RAG is hybrid (the headline doc)
│   ├── eval-methodology.md      recall@k, document-level labels, LLM-judge caveats
│   └── tradeoffs.md             8 design decisions, cost/benefit for each
├── app/
│   ├── main.py                  FastAPI app
│   ├── config.py                env-driven settings
│   ├── db.py                    pgvector connection pool
│   ├── schema.sql               documents + chunks(embedding vector(384))
│   ├── embeddings.py            bge-small wrapper, query/passage prefix asymmetry
│   ├── generation.py            Gemini 2.5 Flash, grounded + cited, refuse-on-no-context
│   ├── eval.py                  recall@k + MRR harness
│   ├── chunking/                recursive + semantic strategies
│   ├── retrieval/               vector, bm25, hybrid (RRF), rerank
│   └── routes/                  /ingest, /query, /eval
├── corpus/                      12 short markdown documents
├── eval_set.json                15 labeled queries across 5 failure-mode categories
├── tests/                       pure-logic tests (no API, no DB)
├── scripts/
│   ├── seed.py                  ingest corpus/ directly via Python (no HTTP)
│   └── run_eval.py              run all four configs, print markdown table
├── docker-compose.yml           postgres:16 + pgvector
└── requirements.txt
```

## API

| Endpoint | Purpose |
|---|---|
| `POST /ingest` | Upload a markdown file; chunk, embed, persist. Accepts `strategy=recursive\|semantic`, `chunk_size`, `chunk_overlap`. |
| `POST /query` | Retrieve relevant chunks and (optionally) generate an answer. Accepts `mode=vector\|bm25\|hybrid`, `rerank=true\|false`, `generate=true\|false`, `top_k`. |
| `POST /eval` | Run recall@k + MRR across all four configs against an inline labeled set. |
| `GET /healthz` | Liveness probe. |

The `/query` response includes the answer, the citation list, the chunk texts that grounded it, and a per-stage `latency_ms` breakdown — retrieval, rerank, generation — so the cost of each stage stays visible.

## Tests

```bash
pytest
```

29 pure-logic tests covering chunking edge cases, RRF merge invariants, recall@k math, BM25 tokenisation (including the acronym/version-string properties that motivate hybrid retrieval), and the refuse-on-no-context contract. No API key required; no Postgres required. The heavier integration paths (vector search against pgvector, end-to-end generation against Gemini) are exercised by `scripts.seed` and `scripts.run_eval` against a real environment.

## Reading order

If you have ten minutes: this README, then `docs/hybrid-search.md`.

If you have thirty: add `docs/chunking.md`, `docs/tradeoffs.md`, and `app/retrieval/hybrid.py`.

## Stack

- Python 3.11+, FastAPI, Postgres 16 + pgvector
- Local embeddings: `BAAI/bge-small-en-v1.5` via sentence-transformers
- Local reranker: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- Generation: Gemini 2.5 Flash via `google-genai`
- BM25: `rank_bm25`
- Tests: pytest (mocked SDKs, no live API calls)

No LangChain, no LlamaIndex — see `docs/tradeoffs.md` #8 for why.
